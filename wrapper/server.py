"""HTTP server wrapping the tier router. Start with: python -m wrapper.server"""

import argparse
import json
import os
import sys
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import requests as _requests

sys.path.insert(0, str(Path(__file__).parent))
import llama_backend
import tier_router
from protocol import Request

from logging_utils import WaldoSpellsLogger

logger = WaldoSpellsLogger("server")

# llama-server port for the Smart tier (Qwen2.5-3B-Instruct).
# Kept distinct from production 8080 so wrapper can proxy without a naming clash.
_LLAMA_PORT = int(os.environ.get("LLAMA_SERVER_PORT", "8081"))
_LLAMA_HOST = os.environ.get("LLAMA_SERVER_HOST", "127.0.0.1")

# Hardware gate: Smart tier requires at least this much RAM (bytes).
# 8 GB is the minimum for comfortable CPU-only inference with a 3B Q4 model.
_SMART_RAM_FLOOR_BYTES = 8 * 1024 * 1024 * 1024


def _system_ram_bytes() -> int:
    """Return total system RAM in bytes by reading /proc/meminfo."""
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    # MemTotal:      12345678 kB
                    kb = int(line.split()[1])
                    return kb * 1024
    except OSError:
        logger.error("Failed to read /proc/meminfo for RAM detection", exc_info=True)
    return 0


def _smart_hardware_ok() -> bool:
    """True when available RAM meets the Smart tier minimum (8 GB).

    Delegates to llama_backend.is_smart_hardware_ok() which uses
    psutil.virtual_memory().available so in-use memory is accounted for.
    _system_ram_bytes() and _SMART_RAM_FLOOR_BYTES are retained for
    backward compatibility with existing tests.
    """
    return llama_backend.is_smart_hardware_ok()


def _llama_server_reachable() -> bool:
    """Ping llama-server health endpoint. Returns False if not running."""
    try:
        r = _requests.get(f"http://{_LLAMA_HOST}:{_LLAMA_PORT}/health", timeout=2)
        return r.status_code == 200
    except _requests.exceptions.RequestException:
        logger.error("llama-server health check failed", exc_info=True)
        return False


class AnalyzeHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress per-request noise

    def _send_json(self, status: int, data: dict) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "ok"})
        elif self.path == "/smart_status":
            self._handle_smart_status()
        else:
            self._send_json(404, {"error": "not_found"})

    def _handle_smart_status(self) -> None:
        """Report whether the Smart tier is available.

        Preference order (matches tier_router / T-SPELLS-SMART-CT2-WIRE):
          1. In-process CT2 T5-base (no 8 GB RAM gate, no llama-server)
          2. llama-server on :8081 when available RAM ≥ 8 GB
          3. else unavailable (Edge detection still works; Mid may still run via /analyze)

        Response fields:
          available   — bool: Smart rewrites can run right now
          hardware_ok — bool: host meets the 8 GB *available* RAM floor (llama path)
          server_ok   — bool: llama-server /health OK on port 8081
          backend     — str: ct2 | llama | none
          message     — str: human-readable status for popup / menus
        """
        import t5_smart_backend  # noqa: PLC0415

        ct2_ok = t5_smart_backend.is_available()
        hw_ok = _smart_hardware_ok()
        srv_ok = _llama_server_reachable() if hw_ok else False

        if ct2_ok:
            available = True
            backend = "ct2"
            msg = "Smart tier ready (CT2 T5-base, in-process)"
        elif hw_ok and srv_ok:
            available = True
            backend = "llama"
            msg = "Smart tier ready (llama-server)"
        elif hw_ok and not srv_ok:
            available = False
            backend = "none"
            msg = (
                "Smart offline — CT2 model not loaded; start llama-server on :8081 "
                "or set CT2_SMART_MODEL_PATH"
            )
        else:
            available = False
            backend = "none"
            # desktop often has 11–12 GB total but <8 GB free while browsers run
            msg = (
                "Smart offline — need ~8 GB free RAM for llama, or CT2 path "
                f"(available RAM gate failed; CT2={'on disk if configured' if not ct2_ok else 'ok'})"
            )
            if not ct2_ok:
                msg = (
                    "Smart offline — free ~8 GB RAM for llama-server, or ensure "
                    "models/gec-t5-base-ct2 is present (CT2 Smart, no 8 GB gate)"
                )

        self._send_json(
            200,
            {
                "available": available,
                "hardware_ok": hw_ok,
                "server_ok": srv_ok,
                "backend": backend,
                "message": msg,
            },
        )

    def do_POST(self):
        if self.path == "/analyze":
            self._handle_analyze()
        elif self.path == "/smart":
            self._handle_smart()
        else:
            self._send_json(404, {"error": "not_found"})

    def _read_body(self) -> dict[str, object] | None:
        """Read and JSON-parse the request body.  Returns None on error (response already sent)."""
        length = int(self.headers.get("Content-Length", 0))
        try:
            return json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, ValueError):
            logger.error("Failed to parse request body as JSON", exc_info=True)
            self._send_json(400, {"error": "invalid_json"})
            return None

    def _handle_analyze(self) -> None:
        body = self._read_body()
        if body is None:
            return

        text = body.get("text", "")
        tier = body.get("tier", "fast")
        context_hint = body.get("context_hint")

        if not isinstance(text, str) or not text.strip():
            self._send_json(
                200,
                {
                    "corrections": [],
                    "latency_ms": 0.0,
                    "tier_used": tier,
                    "error": None,
                },
            )
            return

        tier_str: str = tier if isinstance(tier, str) else "fast"
        hint_str: str | None = context_hint if isinstance(context_hint, str) else None

        request = Request(
            tier=tier_str,
            text=text,
            context_hint=hint_str,
            request_id=str(uuid.uuid4()),
        )
        response = tier_router.route(request)
        self._send_json(200, response.to_dict())

    def _handle_smart(self) -> None:
        """Run Smart-tier rewrite via tier_router (CT2 preferred, then llama).

        The extension always talks to port 8765 (the wrapper).  Resolution
        matches tier_router._resolve_smart_backend (T-SPELLS-SMART-CT2-WIRE):
          1. CT2 T5-base in-process when model dir is available — no RAM gate
          2. else llama-server when hardware_ok and server up
          3. else available=false with a clear message (do not silently no-op)

        Note: earlier builds gated /smart on the 8 GB + llama path only, which
        incorrectly blocked CT2 even when models/gec-t5-base-ct2 was on disk.
        """
        body = self._read_body()
        if body is None:
            return

        text = body.get("text", "")
        context_hint = body.get("context_hint")

        if not isinstance(text, str) or not text.strip():
            self._send_json(
                200,
                {
                    "corrections": [],
                    "latency_ms": 0.0,
                    "available": True,
                    "error": None,
                },
            )
            return

        hint_str: str | None = context_hint if isinstance(context_hint, str) else None

        import t5_smart_backend  # noqa: PLC0415

        ct2_ok = t5_smart_backend.is_available()
        hw_ok = _smart_hardware_ok()
        srv_ok = _llama_server_reachable() if hw_ok else False

        if not ct2_ok and not (hw_ok and srv_ok):
            if not hw_ok:
                msg = (
                    "Smart offline — free ~8 GB RAM for llama-server, or place "
                    "CT2 model at models/gec-t5-base-ct2"
                )
                err = "hardware_gate"
            else:
                msg = "Smart offline — start llama-server on :8081 (or use CT2 model path)"
                err = "server_unreachable"
            self._send_json(
                200,
                {
                    "available": False,
                    "corrections": [],
                    "latency_ms": 0.0,
                    "message": msg,
                    "error": err,
                },
            )
            return

        request = Request(
            tier="smart",
            text=text,
            context_hint=hint_str,
            request_id=str(uuid.uuid4()),
        )
        response = tier_router.route(request)
        payload = response.to_dict()
        # If router degraded to mid without real smart, still mark available when
        # we got a smart backend; mid-only is a soft rewrite path.
        payload["available"] = True
        if payload.get("tier_used") == "mid" and not ct2_ok:
            payload["message"] = "Degraded to Mid (T5-small) — Smart backends unavailable"
        self._send_json(200, payload)


def _claim_spells_port(default: int) -> int:
    """Use the one WaldoAI helper. Do not copy port_claim.py into this repo."""
    import sys
    from pathlib import Path

    candidates = []
    env = os.environ.get("WALDO_AI_ROOT")
    if env:
        candidates.append(Path(env))
    candidates.append(Path("/opt/waldo"))
    candidates.append(Path(__file__).resolve().parents[2] / "WaldoAI")
    for root in candidates:
        if (root / "port_claim.py").is_file():
            sys.path.insert(0, str(root))
            from port_claim import claim
            return claim("spells", default)
    return default


def main() -> None:
    parser = argparse.ArgumentParser(description="Waldo Spells local HTTP server")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    port = _claim_spells_port(args.port)

    server = HTTPServer((args.host, port), AnalyzeHandler)
    print(f"Waldo Spells server running at http://{args.host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.shutdown()


if __name__ == "__main__":
    main()
