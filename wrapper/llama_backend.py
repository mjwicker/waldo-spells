"""Smart tier: Qwen2.5-3B-Instruct (standard) or a lighter GGUF (constrained) via llama-server.

Hardware-aware model selection
-------------------------------
The backend detects hardware tier at startup (cached after first call) and selects a model:

  Constrained tier (RAM < 6 GB  OR  logical CPU count ≤ 4 — covers a 4-core low-power laptop):
    → SMART_MODEL_LITE path (lighter GGUF; must complete inference within the 120 s timeout)
    Recommended GGUF: Qwen2.5-1.5B-Instruct-Q4_K_M
    Download: huggingface-cli download Qwen/Qwen2.5-1.5B-Instruct-GGUF \
                  Qwen2.5-1.5B-Instruct-Q4_K_M.gguf --local-dir ~/models/
    Context window used: 1024 tokens (reduced to fit in ~3.6 GB RAM)

  Standard tier and above (RAM ≥ 6 GB, CPU > 4 cores — covers the i5-8400 desktop):
    → SMART_MODEL_FULL path (full 3B GGUF), falling back to LLAMA_MODEL_PATH
    Recommended GGUF: Qwen2.5-3B-Instruct-Q4_K_M (current default)
    Download: huggingface-cli download Qwen/Qwen2.5-3B-Instruct-GGUF \
                  Qwen2.5-3B-Instruct-Q4_K_M.gguf --local-dir ~/models/
    Context window used: 2048 tokens

Setup:
  1. Build llama.cpp and place llama-server in PATH (or set LLAMA_SERVER_BIN).
  2. Set the env vars below and place the appropriate GGUFs on disk.

Environment variables:
  SMART_MODEL_LITE   — absolute path to the lighter GGUF for constrained tier (low-power laptop / <6 GB RAM)
  SMART_MODEL_FULL   — absolute path to the full GGUF for standard tier (falls back to LLAMA_MODEL_PATH)
  LLAMA_MODEL_PATH   — legacy fallback: used when neither SMART_MODEL_LITE/FULL is set or readable
  LLAMA_SERVER_BIN   — path to llama-server binary (default: search PATH)
  LLAMA_SERVER_PORT  — port for llama-server (default: 8081)
  LLAMA_SERVER_HOST  — host for llama-server (default: 127.0.0.1)
"""

import atexit
import json
import os
import re
import shutil
import subprocess
import time

import requests
from protocol import Correction

from logging_utils import WaldoSpellsLogger

logger = WaldoSpellsLogger("llama_backend")

_server_process: subprocess.Popen | None = None

# Cached hardware-tier detection result (set once, reused every call).
_constrained_tier_cache: bool | None = None

# Context window sizes per tier — constrained uses 1024 to fit within ~3.6 GB RAM.
_CTX_SIZE_CONSTRAINED = "1024"
_CTX_SIZE_STANDARD = "2048"

# RAM threshold (GB) below which the machine is classified as constrained.
_CONSTRAINED_RAM_GB = 6.0
# CPU count at-or-below which the machine is classified as constrained (a low-power laptop has 4 cores).
_CONSTRAINED_CPU_COUNT = 4

# Available RAM minimum (GB) for the Smart tier hard gate.
# Checked against psutil.virtual_memory().available so presently running processes
# are accounted for — total RAM alone is not sufficient on loaded machines.
_SMART_AVAIL_RAM_FLOOR_GB = 8.0


def _detect_constrained() -> bool:
    """Return True when the current machine is constrained-tier (low-power laptop / <6 GB RAM / ≤4 CPUs).

    Result is cached after the first call so hardware detection runs at most once per process.
    Uses psutil when installed; falls back to /proc/meminfo on Linux if psutil is absent.
    """
    global _constrained_tier_cache
    if _constrained_tier_cache is not None:
        return _constrained_tier_cache

    cpu_count: int = os.cpu_count() or 1
    total_gb: float | None = None

    try:
        import psutil  # optional; not required for non-smart tiers

        total_gb = psutil.virtual_memory().total / (1024 ** 3)
        cpu_count = psutil.cpu_count(logical=True) or cpu_count
    except ImportError:
        # psutil not installed — try /proc/meminfo (Linux only)
        try:
            with open("/proc/meminfo") as fh:
                for line in fh:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        total_gb = kb / (1024 ** 2)
                        break
        except (OSError, ValueError):
            logger.error(
                "[hardware] RAM detection via /proc/meminfo failed — assuming standard tier",
                exc_info=True,
            )
    except Exception:
        logger.error("[hardware] Unexpected error during hardware detection", exc_info=True)

    if total_gb is not None and total_gb < _CONSTRAINED_RAM_GB:
        logger.info(
            f"[hardware] Constrained tier: {total_gb:.1f} GB RAM < {_CONSTRAINED_RAM_GB} GB threshold"
        )
        _constrained_tier_cache = True
        return True

    if cpu_count <= _CONSTRAINED_CPU_COUNT:
        logger.info(
            f"[hardware] Constrained tier: {cpu_count} logical CPUs ≤ {_CONSTRAINED_CPU_COUNT} threshold"
        )
        _constrained_tier_cache = True
        return True

    ram_label = f"{total_gb:.1f} GB" if total_gb is not None else "unknown"
    logger.info(f"[hardware] Standard tier: {ram_label} RAM, {cpu_count} CPUs")
    _constrained_tier_cache = False
    return False


def get_hardware_tier_label() -> str:
    """Return 'constrained' or 'standard' for logging and harness reporting."""
    return "constrained" if _detect_constrained() else "standard"


def is_smart_hardware_ok() -> bool:
    """Return True when available system RAM meets the Smart-tier minimum (8 GB).

    Uses psutil.virtual_memory().available so the check accounts for memory
    already in use by other processes — total RAM alone is not sufficient on
    loaded machines.  Falls back to /proc/meminfo MemAvailable on Linux when
    psutil is absent.  On detection failure, logs an error and returns True
    (fail-open: model / binary checks in is_available() still gate the tier).
    """
    available_gb: float | None = None

    try:
        import psutil  # optional; not required for non-smart tiers
        available_gb = psutil.virtual_memory().available / (1024 ** 3)
    except ImportError:
        try:
            with open("/proc/meminfo", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("MemAvailable:"):
                        kb = int(line.split()[1])
                        available_gb = kb / (1024 ** 2)
                        break
        except (OSError, ValueError):
            logger.error(
                "[hardware] Available RAM detection via /proc/meminfo failed",
                exc_info=True,
            )
    except Exception:
        logger.error("[hardware] Unexpected error during available RAM detection", exc_info=True)

    if available_gb is None:
        logger.warning(
            "[hardware] Could not detect available RAM — assuming Smart tier hardware OK"
        )
        return True

    ok = available_gb >= _SMART_AVAIL_RAM_FLOOR_GB
    if not ok:
        logger.info(
            f"[hardware] Smart tier hardware gate: {available_gb:.1f} GB available "
            f"< {_SMART_AVAIL_RAM_FLOOR_GB} GB minimum — routing to Mid tier"
        )
    return ok


def _server_bin() -> str | None:
    custom = os.environ.get("LLAMA_SERVER_BIN")
    if custom:
        return custom if os.path.isfile(custom) else None
    return shutil.which("llama-server")


def _model_path() -> str | None:
    """Return the path to the appropriate GGUF for the detected hardware tier.

    Selection order:
      Constrained (RAM < 6 GB or CPU ≤ 4):  SMART_MODEL_LITE → LLAMA_MODEL_PATH
      Standard and above:                    SMART_MODEL_FULL → LLAMA_MODEL_PATH
    """
    is_constrained = _detect_constrained()

    if is_constrained:
        tier_label = "constrained"
        candidates = [
            ("SMART_MODEL_LITE", os.environ.get("SMART_MODEL_LITE")),
            ("LLAMA_MODEL_PATH", os.environ.get("LLAMA_MODEL_PATH")),
        ]
    else:
        tier_label = "standard"
        candidates = [
            ("SMART_MODEL_FULL", os.environ.get("SMART_MODEL_FULL")),
            ("LLAMA_MODEL_PATH", os.environ.get("LLAMA_MODEL_PATH")),
        ]

    for env_var, path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.R_OK):
            logger.info(f"[hardware] {tier_label} tier → {env_var}={path}")
            return path

    # Nothing usable found — caller logs the specific failure.
    logger.warn(
        f"[hardware] No readable model found for {tier_label} tier. "
        f"SMART_MODEL_LITE={os.environ.get('SMART_MODEL_LITE', '(not set)')}, "
        f"SMART_MODEL_FULL={os.environ.get('SMART_MODEL_FULL', '(not set)')}, "
        f"LLAMA_MODEL_PATH={os.environ.get('LLAMA_MODEL_PATH', '(not set)')}"
    )
    return None


def _host() -> str:
    return os.environ.get("LLAMA_SERVER_HOST", "127.0.0.1")


def _port() -> int:
    return int(os.environ.get("LLAMA_SERVER_PORT", "8081"))


def is_available() -> bool:
    """True only when both LLAMA_MODEL_PATH points to a readable file and llama-server is in PATH."""
    model = _model_path()
    if not model:
        path_val = os.environ.get("LLAMA_MODEL_PATH", "(not set)")
        print(
            f"[llama_backend] unavailable: LLAMA_MODEL_PATH={path_val} not found or unreadable",
            flush=True,
        )
        return False
    binary = _server_bin()
    if not binary:
        print(
            "[llama_backend] unavailable: llama-server binary not found in PATH or LLAMA_SERVER_BIN",
            flush=True,
        )
        return False
    return True


def _start_server() -> None:
    """Start llama-server if not already running. Blocks until /health returns 200."""
    global _server_process
    if _server_process is not None and _server_process.poll() is None:
        return  # Already running

    binary = _server_bin()
    model = _model_path()
    host = _host()
    port = _port()

    # Constrained tier uses a reduced context window (1024) to stay within ~3.6 GB RAM;
    # standard tier uses the full 2048-token context.
    ctx_size = _CTX_SIZE_CONSTRAINED if _detect_constrained() else _CTX_SIZE_STANDARD

    cmd = [
        binary,
        "-m",
        model,
        "--host",
        host,
        "--port",
        str(port),
        "-c",
        ctx_size,
        "--n-gpu-layers",
        "0",
    ]
    logger.info(f"Starting llama-server: {' '.join(str(c) for c in cmd if c)}")
    _server_process = subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    atexit.register(_stop_server)

    # Wait until healthy
    health_url = f"http://{host}:{port}/health"
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            r = requests.get(health_url, timeout=2)
            if r.status_code == 200:
                return
        except requests.exceptions.RequestException:
            logger.error("llama-server health poll failed; retrying", exc_info=True)
        if _server_process.poll() is not None:
            raise RuntimeError("llama-server exited unexpectedly during startup")
        time.sleep(1)

    _stop_server()
    raise RuntimeError("llama-server did not become healthy within 60s")


def _stop_server() -> None:
    global _server_process
    if _server_process is not None:
        _server_process.terminate()
        try:
            _server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:  # noqa: S110
            _server_process.kill()
        _server_process = None


_SYSTEM_PROMPT = """\
You are a grammar correction tool. Identify grammatical errors in the text.
Return ONLY a valid JSON object — no prose, no markdown, no extra fields.

Output format (follow this exactly, including bracket and brace order):
{"corrections": [{"original": "wrong word or phrase", "suggestion": "corrected form"}]}

Example with one correction:
Input: "I should of gone earlier."
Output: {"corrections": [{"original": "of", "suggestion": "have"}]}

Example with no errors:
Input: "She went to the store."
Output: {"corrections": []}

Rules:
- Use ONLY square brackets [ ] to delimit the "corrections" array; NEVER use round parentheses ( ) for arrays or structural elements.
- The array MUST be opened by [ immediately after the colon and closed by ] immediately before the final }.
- Each item in the array must be closed with } before the next , or ]
- The array must be closed with ] before the outer }
- Bad example to avoid: {"corrections": [)}  or {"corrections": [...])}  -- wrong closer.
- Preserve the author's meaning. Do not paraphrase or rewrite. Flag only clear errors."""


def _parse_json_with_repair(raw: str) -> dict:
    """Parse JSON from model output, applying bracket/brace repair if needed.

    Qwen2.5-3B can emit malformed JSON such as extra closing braces (`}}]`),
    missing closers, truncation, junk, or mixed brackets/parens (e.g. [) or })
    in place of [] / }]. Apply targeted repairs before raising so the harness
    sees corrections instead of silent drop on "All repair passes failed".

    Repair passes (applied in order until one succeeds):
      1. Direct parse — no repair needed.
      2. Normalize parens/brackets: fix [) → [], }) → }], ) } → ] }  (mixed [) cases).
      3. Replace `}}]` with `}]` (extra closing brace before array close).
      4. Replace `}(...)$` pattern with `}]}` (missing array close bracket).
      5. Truncated array: append outer `}` if ends with `]`.
      6. Strip junk after last `}` (also re-apply paren+brace repairs).
    """
    # Pass 1: try raw parse first
    try:
        return json.loads(raw)
    except json.JSONDecodeError:  # noqa: SIM105
        pass

    repaired = raw

    # Pass 2: normalize parens used as brackets/closers (qwen2.5-3b [) / }) slips)
    # Targeted structural patterns only (bare } ) etc never appear inside "strings")
    # Covers reported: {"corrections": [)}  and {"corrections": [{...}])}
    repaired = re.sub(r"\}\s*\)", "}]", repaired)
    repaired = re.sub(r"\[\s*\)", "[]", repaired)
    repaired = re.sub(r"\)\s*\}", "]}", repaired)
    try:
        result = json.loads(repaired)
        logger.debug("[llama_backend] JSON repaired via pass 2 (paren→bracket normalize [)→[] })→}])")
        return result
    except json.JSONDecodeError:  # noqa: SIM105
        pass

    # Pass 3: replace `}}+]` → `}]`  (one or more extra closing braces before array close)
    repaired = re.sub(r"\}(\}+)\]", "}]", repaired)
    try:
        result = json.loads(repaired)
        logger.debug("[llama_backend] JSON repaired via pass 3 (}}] → }])")
        return result
    except json.JSONDecodeError:  # noqa: SIM105
        pass

    # Pass 4: missing `]` — model emits `}}}` instead of `}]}`.
    # Pattern: last array item ends with `}}+` without a `]` before outer close.
    repaired4 = re.sub(r"\}(\}+)$", "}]}", repaired.rstrip())
    try:
        result = json.loads(repaired4)
        logger.debug("[llama_backend] JSON repaired via pass 4 (}}+ → }]})")
        return result
    except json.JSONDecodeError:  # noqa: SIM105
        pass

    # Pass 5: truncated — missing closing `}` after array; append it
    repaired5 = repaired.rstrip()
    if repaired5.endswith("]"):
        candidate = repaired5 + "}"
        try:
            result = json.loads(candidate)
            logger.debug("[llama_backend] JSON repaired via pass 5 (appended outer })")
            return result
        except json.JSONDecodeError:  # noqa: SIM105
            pass

    # Pass 6: strip junk after the last valid `}` and retry
    last_brace = raw.rfind("}")
    if last_brace != -1:
        candidate = raw[: last_brace + 1]
        # Apply paren-normalize + brace repairs on truncated string too
        candidate = re.sub(r"\}\s*\)", "}]", candidate)
        candidate = re.sub(r"\[\s*\)", "[]", candidate)
        candidate = re.sub(r"\}(\}+)\]", "}]", candidate)
        try:
            result = json.loads(candidate)
            logger.debug(
                "[llama_backend] JSON repaired via pass 6 (truncated at last })"
            )
            return result
        except json.JSONDecodeError:  # noqa: SIM105
            pass

    # All passes failed — let the caller handle it
    raise json.JSONDecodeError("All repair passes failed", raw, 0)


def correct(text: str, context_hint: str | None = None) -> list[Correction]:
    """
    Grammar correction via Qwen2.5-3B-Instruct through llama-server.

    Raises RuntimeError if not available (is_available() is False).
    Returns empty list if model finds no errors or JSON parsing fails.
    """
    if not is_available():
        missing = []
        if not _model_path():
            missing.append("LLAMA_MODEL_PATH not set or file not found")
        if not _server_bin():
            missing.append("llama-server binary not found")
        raise RuntimeError(
            "Smart tier unavailable: " + "; ".join(missing) + "\n"
            "Install: build llama.cpp (https://github.com/ggerganov/llama.cpp) and set LLAMA_MODEL_PATH."
        )

    _start_server()

    user_content = text
    if context_hint:
        user_content = f"[Context: {context_hint}]\n{text}"

    payload = {
        "model": "qwen",
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.0,
        "max_tokens": 4096,
        "response_format": {"type": "json_object"},
    }

    host = _host()
    port = _port()
    url = f"http://{host}:{port}/v1/chat/completions"

    try:
        resp = requests.post(url, json=payload, timeout=120)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        _stop_server()
        logger.error("llama-server timed out after 120s", exc_info=True)
        return []
    except requests.exceptions.RequestException as e:
        logger.error(f"llama-server request failed: {e}", exc_info=True)
        return []

    try:
        body = resp.json()
        # Defensive: check for truncation due to token limit
        finish_reason = body.get("choices", [{}])[0].get("finish_reason")
        if finish_reason == "length":
            logger.warn(
                "llama-server response truncated (finish_reason: length); max_tokens may be insufficient. Returning empty results.",
            )
            return []
        raw = body["choices"][0]["message"]["content"]
        data = _parse_json_with_repair(raw)
    except (KeyError, IndexError, json.JSONDecodeError, ValueError) as e:
        logger.error(
            f"Failed to parse llama-server response: {e} — raw: {resp.text[:200]}",
            exc_info=True,
        )
        return []

    corrections: list[Correction] = []
    seen_starts: set = set()
    for item in data.get("corrections", []):
        try:
            original = item["original"]
            suggestion = item["suggestion"]
            if not original or not suggestion:
                continue
            # LLMs report unreliable offsets — find the span ourselves.
            start = text.find(original)
            if start == -1:
                # Try case-insensitive match
                lower_text = text.lower()
                lower_orig = original.lower()
                start = lower_text.find(lower_orig)
                if start == -1:
                    continue
                original = text[start : start + len(original)]
            if start in seen_starts:
                continue
            seen_starts.add(start)
            end = start + len(original)
            corrections.append(
                Correction(
                    start=start,
                    end=end,
                    original=original,
                    suggestions=[suggestion],
                    type="grammar",
                )
            )
        except (KeyError, TypeError, ValueError):  # noqa: SIM105
            continue

    return corrections
