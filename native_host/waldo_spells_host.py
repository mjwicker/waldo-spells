#!/usr/bin/env python3
"""Firefox native-messaging host for Waldo Spells backend lifecycle.

Speaks length-prefixed JSON on stdio (WebExtensions native messaging).
Does NOT replace HTTP analyze on :8765 — only ensure_up / status / ping.

Install: scripts/install_native_host.sh
"""

from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# Repo root = parent of native_host/
_HOST_DIR = Path(__file__).resolve().parent
_REPO = _HOST_DIR.parent
_DEFAULT_PORT = 8765
_HEALTH_URL = f"http://127.0.0.1:{_DEFAULT_PORT}/health"
_LOG_DIR = _REPO / "waldospells_data" / "logs"
_LOG_PATH = _LOG_DIR / "native_host.log"
_PID_PATH = _REPO / "waldospells_data" / "wrapper_server.pid"
_CONFIG_PATH = _HOST_DIR / "host_config.json"

# Prefer config written by install script; else env; else sys.executable
def _python_exe() -> str:
    if _CONFIG_PATH.exists():
        try:
            cfg = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
            p = cfg.get("python")
            if p and Path(p).exists():
                return str(p)
        except Exception:
            pass
    return os.environ.get("WALDO_SPELLS_PYTHON") or sys.executable


def _log(msg: str) -> None:
    try:
        _LOG_DIR.mkdir(parents=True, exist_ok=True)
        with _LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}\n")
    except OSError:
        pass


def _read_message() -> dict | None:
    """Read one native-messaging message from stdin. None on EOF."""
    raw_len = sys.stdin.buffer.read(4)
    if not raw_len or len(raw_len) < 4:
        return None
    (length,) = struct.unpack("<I", raw_len)
    if length == 0 or length > 10_000_000:
        return None
    data = sys.stdin.buffer.read(length)
    if len(data) < length:
        return None
    try:
        return json.loads(data.decode("utf-8"))
    except json.JSONDecodeError:
        return {"cmd": "_invalid"}


def _send_message(payload: dict) -> None:
    encoded = json.dumps(payload).encode("utf-8")
    sys.stdout.buffer.write(struct.pack("<I", len(encoded)))
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()


def server_ok(timeout: float = 2.0) -> bool:
    try:
        req = urllib.request.Request(_HEALTH_URL, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False


def _spawn_server() -> subprocess.Popen | None:
    """Start `python -m wrapper.server` detached; return Popen or None."""
    python = _python_exe()
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    try:
        _LOG_DIR.mkdir(parents=True, exist_ok=True)
        log_fh = open(_LOG_PATH, "a", encoding="utf-8")  # noqa: SIM115
        proc = subprocess.Popen(
            [python, "-m", "wrapper.server"],
            cwd=str(_REPO),
            env=env,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            close_fds=True,
        )
        try:
            _PID_PATH.parent.mkdir(parents=True, exist_ok=True)
            _PID_PATH.write_text(str(proc.pid), encoding="utf-8")
        except OSError:
            pass
        _log(f"spawned wrapper.server pid={proc.pid} python={python}")
        return proc
    except OSError as exc:
        _log(f"spawn failed: {exc}")
        return None


def ensure_up(wait_s: float = 10.0) -> dict:
    if server_ok():
        return {"ok": True, "status": "already_up", "port": _DEFAULT_PORT}

    proc = _spawn_server()
    if proc is None:
        return {
            "ok": False,
            "error": "spawn_failed",
            "hint": f"Could not start wrapper.server; see {_LOG_PATH}",
        }

    deadline = time.time() + wait_s
    while time.time() < deadline:
        if server_ok(timeout=1.0):
            return {
                "ok": True,
                "status": "started",
                "port": _DEFAULT_PORT,
                "pid": proc.pid,
            }
        # Process died early?
        if proc.poll() is not None:
            return {
                "ok": False,
                "error": "server_exited",
                "hint": f"wrapper.server exited with code {proc.returncode}; see {_LOG_PATH}",
            }
        time.sleep(0.4)

    return {
        "ok": False,
        "error": "health_timeout",
        "hint": f"Server started but /health not OK within {wait_s}s; see {_LOG_PATH}",
        "pid": proc.pid,
    }


def status() -> dict:
    ok = server_ok()
    pid = None
    if _PID_PATH.exists():
        try:
            pid = int(_PID_PATH.read_text(encoding="utf-8").strip())
        except (ValueError, OSError):
            pid = None
    return {"ok": True, "server_ok": ok, "pid": pid, "port": _DEFAULT_PORT}


def handle(msg: dict) -> dict:
    cmd = (msg or {}).get("cmd") or (msg or {}).get("action")
    if cmd == "ping":
        return {"ok": True, "pong": True}
    if cmd == "status":
        return status()
    if cmd == "ensure_up":
        return ensure_up()
    if cmd == "_invalid":
        return {"ok": False, "error": "invalid_json"}
    return {"ok": False, "error": f"unknown_cmd:{cmd}"}


def main() -> int:
    # One-shot CLI for install smoke / debugging (not native-messaging framing)
    if len(sys.argv) > 1 and sys.argv[1] in ("--ping", "--status", "--ensure-up"):
        arg = sys.argv[1]
        if arg == "--ping":
            print(json.dumps({"ok": True, "pong": True}))
            return 0
        if arg == "--status":
            print(json.dumps(status()))
            return 0
        print(json.dumps(ensure_up()))
        return 0

    _log("native host session start")
    while True:
        msg = _read_message()
        if msg is None:
            break
        try:
            reply = handle(msg)
        except Exception as exc:
            _log(f"handle error: {exc}")
            reply = {"ok": False, "error": type(exc).__name__, "hint": str(exc)[:200]}
        _send_message(reply)
    _log("native host session end")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
