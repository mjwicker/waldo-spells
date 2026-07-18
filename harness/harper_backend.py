"""Harness-only Harper peer tier (rule/pattern English linter).

Uses the release ``harper-cli`` binary (preferred) to produce span lints that
map onto ``wrapper.protocol.Correction`` for 1:1 comparison with Fast/Edge.

Not wired into production ``tier_router`` / the extension — research + harness only.

Environment:
  HARPER_CLI  — absolute path to harper-cli (default: WaldoSpells/tools/harper/harper-cli)
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_CLI = _REPO_ROOT / "tools" / "harper" / "harper-cli"
_EMPTY_USER_DICT = _REPO_ROOT / "tools" / "harper" / "empty-user-dict.txt"

# Kind strings from harper-cli JSON → protocol Correction.type
_KIND_TO_TYPE = {
    "Spelling": "spelling",
    "Grammar": "grammar",
    "Style": "style",
    "Miscellaneous": "grammar",
    "WordUsage": "grammar",
    "Enhancement": "style",
    "Formatting": "style",
    "Readability": "style",
}


def _cli_path() -> Optional[Path]:
    env = os.environ.get("HARPER_CLI")
    if env:
        p = Path(env)
        if p.is_file() and os.access(p, os.X_OK):
            return p
    if _DEFAULT_CLI.is_file() and os.access(_DEFAULT_CLI, os.X_OK):
        return _DEFAULT_CLI
    which = shutil.which("harper-cli")
    if which:
        return Path(which)
    return None


def is_available() -> bool:
    """True when harper-cli is present and executable."""
    return _cli_path() is not None


def cli_binary_size_bytes() -> Optional[int]:
    p = _cli_path()
    if p is None:
        return None
    try:
        return p.stat().st_size
    except OSError:
        return None


def _ensure_empty_user_dict() -> Path:
    """Avoid noisy 'no user dictionary' notes polluting stderr/stdout."""
    _EMPTY_USER_DICT.parent.mkdir(parents=True, exist_ok=True)
    if not _EMPTY_USER_DICT.is_file():
        _EMPTY_USER_DICT.write_text("", encoding="utf-8")
    return _EMPTY_USER_DICT


def _parse_suggestion(raw: str) -> str:
    """Turn 'Replace with: “a”' into 'a' when possible."""
    raw = (raw or "").strip()
    m = re.search(r"[“\"](.+?)[”\"]", raw)
    if m:
        return m.group(1)
    m = re.search(r"Replace with:\s*(.+)$", raw, re.I)
    if m:
        return m.group(1).strip().strip("“”\"'")
    return raw


def _lint_type(kind: str) -> str:
    return _KIND_TO_TYPE.get(kind, "grammar")


def _lints_to_corrections(text: str, lints: List[Dict[str, Any]]) -> List[Any]:
    """Map Harper JSON lints to protocol.Correction objects."""
    # Import here so harness can load this module without wrapper on sys.path yet.
    import sys

    wrapper = str(_REPO_ROOT / "wrapper")
    if wrapper not in sys.path:
        sys.path.insert(0, wrapper)
    from protocol import Correction

    out: List[Correction] = []
    n = len(text)
    for lint in lints:
        span = lint.get("span") or {}
        start = int(span.get("char_start", 0))
        end = int(span.get("char_end", start))
        start = max(0, min(start, n))
        end = max(start, min(end, n))
        original = lint.get("matched_text") or text[start:end]
        suggestions_raw = lint.get("suggestions") or []
        suggestions = [_parse_suggestion(s) for s in suggestions_raw if s]
        if not suggestions and lint.get("message"):
            suggestions = [str(lint["message"])]
        out.append(
            Correction(
                start=start,
                end=end,
                original=original,
                suggestions=suggestions[:5],
                type=_lint_type(str(lint.get("kind") or "Miscellaneous")),
            )
        )
    return out


def lint_json(text: str, timeout_s: float = 30.0) -> List[Dict[str, Any]]:
    """Run harper-cli lint --format json; return list of lint dicts.

    Exit code 1 with JSON body means lints found (not a hard failure).
    """
    cli = _cli_path()
    if cli is None:
        raise RuntimeError("harper-cli not available")

    user_dict = _ensure_empty_user_dict()
    cmd = [
        str(cli),
        "lint",
        "--format",
        "json",
        "--quiet",
        "--no-color",
        "-u",
        str(user_dict),
        text,
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout_s,
        check=False,
    )
    # stdout should be JSON array even when exit code is 1 (lints found)
    raw = (proc.stdout or "").strip()
    if not raw:
        if proc.returncode not in (0, 1):
            raise RuntimeError(
                f"harper-cli failed rc={proc.returncode}: {(proc.stderr or '')[:400]}"
            )
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"harper-cli non-JSON output: {raw[:300]!r} stderr={(proc.stderr or '')[:200]!r}"
        ) from exc

    lints: List[Dict[str, Any]] = []
    if isinstance(data, list):
        for file_block in data:
            if isinstance(file_block, dict):
                lints.extend(file_block.get("lints") or [])
    elif isinstance(data, dict):
        lints.extend(data.get("lints") or [])
    return lints


def correct(text: str, context_hint: Optional[str] = None) -> List[Any]:
    """Lint text and return protocol.Correction list (context_hint unused)."""
    del context_hint  # dictionary/rules only
    lints = lint_json(text)
    return _lints_to_corrections(text, lints)


def correct_with_latency(text: str) -> tuple[List[Any], float]:
    """Return (corrections, latency_ms)."""
    t0 = time.perf_counter()
    corrections = correct(text)
    return corrections, (time.perf_counter() - t0) * 1000.0


def grammar_label(text: str) -> tuple[str, float]:
    """Any lint → unacceptable; none → acceptable. Returns (label, latency_ms)."""
    t0 = time.perf_counter()
    lints = lint_json(text)
    elapsed = (time.perf_counter() - t0) * 1000.0
    label = "unacceptable" if lints else "acceptable"
    return label, elapsed
