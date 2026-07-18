"""Tests for native_host/waldo_spells_host.py (stdio protocol + ensure_up logic)."""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Repo root on path
_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
if str(_REPO / "native_host") not in sys.path:
    sys.path.insert(0, str(_REPO / "native_host"))

import waldo_spells_host as host  # noqa: E402


def test_handle_ping():
    assert host.handle({"cmd": "ping"}) == {"ok": True, "pong": True}


def test_handle_unknown():
    r = host.handle({"cmd": "nope"})
    assert r["ok"] is False
    assert "unknown" in r["error"]


def test_status_server_down(monkeypatch):
    monkeypatch.setattr(host, "server_ok", lambda timeout=2.0: False)
    r = host.status()
    assert r["ok"] is True
    assert r["server_ok"] is False


def test_ensure_up_already_up(monkeypatch):
    monkeypatch.setattr(host, "server_ok", lambda timeout=2.0: True)
    r = host.ensure_up()
    assert r["ok"] is True
    assert r["status"] == "already_up"


def test_ensure_up_starts_and_waits(monkeypatch):
    calls = {"n": 0}

    def ok_after_two(timeout=2.0):
        calls["n"] += 1
        return calls["n"] >= 3  # first ensure check fail, then wait loop

    monkeypatch.setattr(host, "server_ok", ok_after_two)
    proc = MagicMock()
    proc.pid = 4242
    proc.poll.return_value = None
    monkeypatch.setattr(host, "_spawn_server", lambda: proc)

    r = host.ensure_up(wait_s=2.0)
    assert r["ok"] is True
    assert r["status"] == "started"
    assert r.get("pid") == 4242


def test_ensure_up_spawn_fail(monkeypatch):
    monkeypatch.setattr(host, "server_ok", lambda timeout=2.0: False)
    monkeypatch.setattr(host, "_spawn_server", lambda: None)
    r = host.ensure_up()
    assert r["ok"] is False
    assert r["error"] == "spawn_failed"


def test_stdio_framing_encode_decode():
    """Native messaging uses little-endian uint32 length + UTF-8 JSON body."""
    payload = json.dumps({"cmd": "ping"}).encode("utf-8")
    framed = struct.pack("<I", len(payload)) + payload
    (length,) = struct.unpack("<I", framed[:4])
    assert length == len(payload)
    msg = json.loads(framed[4 : 4 + length].decode("utf-8"))
    assert msg == {"cmd": "ping"}
    reply = host.handle(msg)
    assert reply["pong"] is True
    # Encode reply the same way _send_message does
    encoded = json.dumps(reply).encode("utf-8")
    out = struct.pack("<I", len(encoded)) + encoded
    (n,) = struct.unpack("<I", out[:4])
    body = json.loads(out[4 : 4 + n].decode("utf-8"))
    assert body["ok"] is True
