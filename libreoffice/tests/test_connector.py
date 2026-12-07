"""Tests for libreoffice/connector.py — request-building, no-model-card
scoping, and the resend guard.

Network calls are mocked throughout; nothing here makes a real request to
localhost:8765 (the Spells checker may not be running wherever this suite
executes). Matches the T-SPELLS-LIBRE-1 task block's test scenarios:
  - a check sends one paragraph and never the whole document
  - the resend guard drops an unchanged paragraph
plus the no-model-card scoping rule from the "Done when" line (spelling and
grammar do not read the no-model card).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

_LIBREOFFICE_DIR = Path(__file__).resolve().parents[1]
if str(_LIBREOFFICE_DIR) not in sys.path:
    sys.path.insert(0, str(_LIBREOFFICE_DIR))

import connector  # noqa: E402

_ON_SCREEN = "The ledger means the book of accounts. The committee approved it."
_UNSEEN = "UNSEEN-REST-9f3c the rest of the document stays off screen."


@pytest.fixture(autouse=True)
def _clear_idle_notes():
    """Idle notes are process-wide on the card. Don't leak them across tests."""
    connector.clear_idle_notes()
    yield
    connector.clear_idle_notes()


class _Screen:
    """On-screen section plus an unseen rest that raises if anything reads it."""

    def __init__(self, on_screen: str, unseen: str) -> None:
        self._on_screen = on_screen
        self._unseen = unseen
        self.on_screen_reads = 0
        self.unseen_reads = 0

    def section_on_screen(self) -> str:
        self.on_screen_reads += 1
        return self._on_screen

    def rest_of_document(self) -> str:
        self.unseen_reads += 1
        raise AssertionError("unseen rest of the document was read")


def _mock_response(body: dict):
    """Stand in for the context manager urlopen() returns."""
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(body).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = False
    return mock_resp


class TestSendCheckPayloadShape:
    """A check sends exactly one paragraph's text — never a whole document."""

    def test_fast_check_sends_only_the_paragraph_text(self):
        paragraph = "This is the only paragraph that should be sent."
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            connector.send_check(paragraph, tier="fast")

        sent_request = mock_open.call_args[0][0]
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        assert sent_payload["text"] == paragraph
        assert sent_request.full_url == connector.ANALYZE_URL

    def test_smart_check_hits_the_smart_endpoint(self):
        paragraph = "Smart-tier paragraph."
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": [], "available": True}),
        ) as mock_open:
            connector.send_check(paragraph, tier="smart")

        sent_request = mock_open.call_args[0][0]
        assert sent_request.full_url == connector.SMART_URL
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        assert sent_payload["text"] == paragraph


class TestNoModelCardScoping:
    """The no-model card (title/heading/names) rides only on a smart check;
    plain spelling/grammar requests must never carry it."""

    @staticmethod
    def _card():
        return connector.NoModelCard(
            title="My Report", heading="Introduction", names=("Ada", "Grace")
        )

    def test_smart_check_includes_the_card(self):
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            connector.send_check("A paragraph.", tier="smart", card=self._card())

        sent_request = mock_open.call_args[0][0]
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        assert sent_payload["context_hint"] is not None
        hint = json.loads(sent_payload["context_hint"])
        assert hint == {
            "title": "My Report",
            "heading": "Introduction",
            "names": ["Ada", "Grace"],
        }

    def test_fast_check_never_includes_the_card(self):
        """Even if a caller passes a card by mistake, a plain check drops it."""
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            connector.send_check("A paragraph.", tier="fast", card=self._card())

        sent_request = mock_open.call_args[0][0]
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        assert sent_payload["context_hint"] is None
        assert "Ada" not in json.dumps(sent_payload)

    def test_better_tier_never_includes_the_card(self):
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            connector.send_check("A paragraph.", tier="better", card=self._card())

        sent_request = mock_open.call_args[0][0]
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        assert sent_payload["context_hint"] is None

    def test_smart_check_with_empty_card_sends_no_hint(self):
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            connector.send_check(
                "A paragraph.", tier="smart", card=connector.NoModelCard()
            )

        sent_request = mock_open.call_args[0][0]
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        assert sent_payload["context_hint"] is None


class TestResendGuard:
    """An unchanged paragraph is not resent after a keystroke; a real edit
    (even one character) does get resent."""

    def test_unchanged_paragraph_is_not_resent(self):
        guard = connector.ResendGuard()
        text = "The quick brown fox."
        assert guard.should_send(text) is True
        guard.mark_sent(text)
        assert guard.should_send(text) is False

    def test_changed_paragraph_is_resent(self):
        guard = connector.ResendGuard()
        guard.mark_sent("The quick brown fox.")
        assert guard.should_send("The quick brown fox!") is True

    def test_guard_suppresses_second_network_call_for_unchanged_text(self):
        guard = connector.ResendGuard()
        text = "Unchanged paragraph."

        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            for _ in range(2):  # simulate two keystrokes, same resulting text
                if guard.should_send(text):
                    connector.send_check(text, tier="fast")
                    guard.mark_sent(text)

        assert mock_open.call_count == 1

    def test_guard_allows_resend_after_a_real_edit(self):
        guard = connector.ResendGuard()
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            for text in ("Original paragraph.", "Original paragraph edited."):
                if guard.should_send(text):
                    connector.send_check(text, tier="fast")
                    guard.mark_sent(text)

        assert mock_open.call_count == 2


class TestSendCheckEdgeCases:
    def test_empty_text_never_hits_the_network(self):
        with patch("connector.urllib.request.urlopen") as mock_open:
            result = connector.send_check("   ", tier="fast")

        mock_open.assert_not_called()
        assert result["corrections"] == []

    def test_network_error_is_handled_without_raising(self):
        with patch("connector.urllib.request.urlopen", side_effect=OSError("down")):
            result = connector.send_check("Some text.", tier="fast")

        assert result["error"] == "server_unreachable"


class TestIdleSmartNote:
    """A scripted pause writes voice, tense, and one defined term once.

    The note lives on the document card. A later smart check reuses those
    lines and does not call the model again. Spelling and grammar never
    receive them. The model is given only the on-screen section.
    """

    def test_one_pause_writes_one_note_and_the_second_check_reuses_it(self):
        screen = _Screen(_ON_SCREEN, _UNSEEN)
        calls: list[str] = []

        def model(text: str) -> connector.IdleNote:
            calls.append(text)
            return connector.IdleNote(
                voice="formal", tense="past", defined_term="ledger"
            )

        base = connector.NoModelCard(title="Report", heading="Accounts", names=("Ada",))
        noted = connector.note_on_pause(base, screen, model=model, is_tower=True)

        assert calls == [_ON_SCREEN]
        assert _UNSEEN not in calls[0]
        assert screen.on_screen_reads == 1
        assert screen.unseen_reads == 0
        assert noted.voice == "formal"
        assert noted.tense == "past"
        assert noted.defined_term == "ledger"
        assert noted.title == "Report"
        assert connector.stored_idle_note() == connector.IdleNote(
            "formal", "past", "ledger"
        )

        reused = connector.note_on_pause(base, screen, model=model, is_tower=True)
        assert calls == [_ON_SCREEN]
        assert screen.on_screen_reads == 1
        assert screen.unseen_reads == 0
        assert reused.defined_term == "ledger"

        paragraph = "The next sentence is short."
        with patch(
            "connector.urllib.request.urlopen",
            return_value=_mock_response({"corrections": []}),
        ) as mock_open:
            connector.send_check(paragraph, tier="smart", card=base)

        assert calls == [_ON_SCREEN]
        sent_request = mock_open.call_args[0][0]
        assert sent_request.full_url == connector.SMART_URL
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        assert sent_payload["text"] == paragraph
        assert _UNSEEN not in sent_request.data.decode("utf-8")
        hint = json.loads(sent_payload["context_hint"])
        assert hint["voice"] == "formal"
        assert hint["tense"] == "past"
        assert hint["defined_term"] == "ledger"
        assert hint["title"] == "Report"
        assert hint["names"] == ["Ada"]

    def test_pause_keeps_one_short_term(self):
        def model(text: str) -> dict:
            assert text == _ON_SCREEN
            return {
                "voice": "formal\nchatty",
                "tense": " past ",
                "defined_term": ["ledger", "journal"],
            }

        card = connector.note_on_pause(None, _ON_SCREEN, model=model, is_tower=True)
        assert card.voice == "formal"
        assert card.tense == "past"
        assert card.defined_term == "ledger"

        calls = {"n": 0}

        def again(_text: str) -> dict:
            calls["n"] += 1
            return {"voice": "casual", "tense": "future", "defined_term": "other"}

        reused = connector.note_on_pause(
            None, "A different section.", model=again, is_tower=True
        )
        assert calls["n"] == 0
        assert reused.defined_term == "ledger"

    def test_blank_section_does_not_call_the_model(self):
        calls: list[str] = []

        def model(text: str) -> connector.IdleNote:
            calls.append(text)
            return connector.IdleNote(
                voice="formal", tense="past", defined_term="ledger"
            )

        result = connector.note_on_pause(
            connector.NoModelCard(title="Report"), "  \n", model=model, is_tower=True
        )
        assert calls == []
        assert result.title == "Report"
        assert result.voice == ""
        assert connector.stored_idle_note() is None

    def test_spelling_and_grammar_do_not_read_the_note(self):
        connector._IDLE_NOTES["current"] = connector.IdleNote(
            "formal", "past", "ledger"
        )
        card = connector.NoModelCard(
            title="Report",
            heading="Intro",
            names=("Ada",),
            voice="formal",
            tense="past",
            defined_term="ledger",
        )
        for tier in ("fast", "better"):
            with patch(
                "connector.urllib.request.urlopen",
                return_value=_mock_response({"corrections": []}),
            ) as mock_open:
                connector.send_check("A paragraph.", tier=tier, card=card)

            sent_request = mock_open.call_args[0][0]
            assert sent_request.full_url == connector.ANALYZE_URL
            sent_payload = json.loads(sent_request.data.decode("utf-8"))
            assert sent_payload["context_hint"] is None
            blob = json.dumps(sent_payload)
            assert "formal" not in blob
            assert "ledger" not in blob
            assert "Ada" not in blob

    def test_smaller_machine_skips_the_note_and_does_not_read_the_section(self):
        screen = _Screen(_ON_SCREEN, _UNSEEN)
        calls: list[str] = []

        def model(text: str) -> connector.IdleNote:
            calls.append(text)
            return connector.IdleNote(
                voice="formal", tense="past", defined_term="ledger"
            )

        card = connector.NoModelCard(
            title="Report", voice="formal", tense="past", defined_term="ledger"
        )
        result = connector.note_on_pause(card, screen, model=model, is_tower=False)

        assert calls == []
        assert screen.on_screen_reads == 0
        assert screen.unseen_reads == 0
        assert result.title == "Report"
        assert result.voice == ""
        assert result.tense == ""
        assert result.defined_term == ""
        assert connector.stored_idle_note() is None

    def test_tower_is_only_the_standard_hardware_tier(self, monkeypatch):
        monkeypatch.setattr(connector, "_hardware_tier_label", lambda: "constrained")
        assert connector._machine_is_tower() is False
        monkeypatch.setattr(connector, "_hardware_tier_label", lambda: "standard")
        assert connector._machine_is_tower() is True
        monkeypatch.setattr(connector, "_hardware_tier_label", lambda: "laptop")
        assert connector._machine_is_tower() is False

        screen = _Screen(_ON_SCREEN, _UNSEEN)
        calls: list[str] = []

        def model(text: str) -> connector.IdleNote:
            calls.append(text)
            return connector.IdleNote(
                voice="formal", tense="past", defined_term="ledger"
            )

        monkeypatch.setattr(connector, "_machine_is_tower", lambda: False)
        skipped = connector.note_on_pause(
            connector.NoModelCard(title="Report"), screen, model=model
        )
        assert calls == []
        assert screen.on_screen_reads == 0
        assert skipped.voice == ""

    def test_hardware_label_uses_the_existing_smart_tier_gate(self):
        wrapper = str(Path(__file__).resolve().parents[2] / "wrapper")
        if wrapper not in sys.path:
            sys.path.insert(0, wrapper)
        import llama_backend

        previous = llama_backend._constrained_tier_cache
        try:
            llama_backend._constrained_tier_cache = False
            assert connector._hardware_tier_label() == "standard"
            assert connector._machine_is_tower() is True
            llama_backend._constrained_tier_cache = True
            assert connector._hardware_tier_label() == "constrained"
            assert connector._machine_is_tower() is False
        finally:
            llama_backend._constrained_tier_cache = previous

    def test_default_model_sees_only_the_on_screen_section(self, monkeypatch):
        screen = _Screen(_ON_SCREEN, _UNSEEN)
        posts: list[tuple] = []

        def fake_post(url, payload, timeout=5.0):
            posts.append((url, payload, timeout))
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "voice": "formal",
                                    "tense": "past",
                                    "defined_term": "ledger",
                                }
                            )
                        }
                    }
                ]
            }

        monkeypatch.setattr(connector, "_post", fake_post)
        card = connector.note_on_pause(
            connector.NoModelCard(title="Report"), screen, is_tower=True
        )

        assert len(posts) == 1
        url, payload, _timeout = posts[0]
        assert url.endswith("/v1/chat/completions")
        assert payload["messages"][1] == {"role": "user", "content": _ON_SCREEN}
        assert _UNSEEN not in json.dumps(payload)
        assert "Report" not in json.dumps(payload)
        assert screen.unseen_reads == 0
        assert screen.on_screen_reads == 1
        assert card.voice == "formal"
        assert card.tense == "past"
        assert card.defined_term == "ledger"

        again = connector.note_on_pause(
            connector.NoModelCard(title="Report"), screen, is_tower=True
        )
        assert len(posts) == 1
        assert again.voice == "formal"
        assert screen.on_screen_reads == 1
        assert screen.unseen_reads == 0
