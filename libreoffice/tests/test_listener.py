"""Tests for libreoffice/listener.py's orchestration logic
(check_current_paragraph) — the part that does not require a live
LibreOffice process.

extract_current_paragraph / extract_card (the actual UNO text-cursor walk)
and the XSelectionChangeListener event class genuinely need a running
soffice process with a document open to exercise end to end; there is no
LibreOffice instance in this environment to drive one. That is the narrow,
explicitly-allowed exception noted in the T-SPELLS-LIBRE-1 cycle report's
Issues section. What's tested here — tier/card routing and the resend
guard at the listener layer — has no such dependency: extraction is
patched out so only the orchestration decision is under test.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

_LIBREOFFICE_DIR = Path(__file__).resolve().parents[1]
if str(_LIBREOFFICE_DIR) not in sys.path:
    sys.path.insert(0, str(_LIBREOFFICE_DIR))

import connector  # noqa: E402
import listener  # noqa: E402


def test_module_imports_without_a_live_libreoffice_process():
    """listener.py must stay importable outside soffice (no UNO available)."""
    assert listener._has_uno is False


class TestCheckCurrentParagraphRouting:
    def setup_method(self):
        listener._GUARDS.clear()

    def test_plain_check_sends_fast_tier_with_no_card(self):
        doc = object()
        with (
            patch("listener.extract_current_paragraph", return_value="Paragraph text."),
            patch("listener.extract_card") as mock_card,
            patch("connector.send_check", return_value={"corrections": []}) as mock_send,
        ):
            result = listener.check_current_paragraph(doc, smart=False)

        mock_card.assert_not_called()
        mock_send.assert_called_once_with("Paragraph text.", tier="fast")
        assert result == {"corrections": []}

    def test_smart_check_sends_smart_tier_with_the_card(self):
        doc = object()
        card = connector.NoModelCard(title="T", heading="H", names=("N",))
        with (
            patch("listener.extract_current_paragraph", return_value="Paragraph text."),
            patch("listener.extract_card", return_value=card) as mock_card,
            patch("connector.send_check", return_value={"corrections": []}) as mock_send,
        ):
            result = listener.check_current_paragraph(doc, smart=True)

        mock_card.assert_called_once_with(doc)
        mock_send.assert_called_once_with(
            "Paragraph text.",
            tier=connector.SMART_TIER,
            card=card,
            doc_key=listener.doc_key_for(doc),
        )
        assert result == {"corrections": []}

    def test_resend_guard_suppresses_an_unchanged_paragraph(self):
        doc = object()
        with (
            patch("listener.extract_current_paragraph", return_value="Same text."),
            patch("connector.send_check", return_value={"corrections": []}) as mock_send,
        ):
            first = listener.check_current_paragraph(doc, smart=False)
            second = listener.check_current_paragraph(doc, smart=False)  # unchanged

        assert first is not None
        assert second is None  # resend guard dropped it
        mock_send.assert_called_once()

    def test_resend_guard_allows_a_real_edit_through(self):
        doc = object()
        texts = iter(["Original.", "Original edited."])
        with (
            patch("listener.extract_current_paragraph", side_effect=lambda _doc: next(texts)),
            patch("connector.send_check", return_value={"corrections": []}) as mock_send,
        ):
            listener.check_current_paragraph(doc, smart=False)
            listener.check_current_paragraph(doc, smart=False)

        assert mock_send.call_count == 2


class _FakeTimer:
    """Stand-in for threading.Timer. Tests fire the callback themselves."""

    def __init__(self, delay: float, fn, args=()):
        self.delay = delay
        self.fn = fn
        self.args = args
        self.cancelled = False
        self.daemon = False

    def cancel(self) -> None:
        self.cancelled = True

    def start(self) -> None:
        return None


class TestPauseNote:
    def setup_method(self):
        listener._GUARDS.clear()
        listener._PAUSE_TIMERS.clear()
        connector.clear_idle_notes()

    def teardown_method(self):
        for timer in list(listener._PAUSE_TIMERS.values()):
            timer.cancel()
        listener._PAUSE_TIMERS.clear()
        connector.clear_idle_notes()

    def test_cursor_move_arms_a_pause_with_only_the_paragraph(self):
        doc = object()
        made: list[_FakeTimer] = []

        def _timer(delay, fn, args=()):
            timer = _FakeTimer(delay, fn, args)
            made.append(timer)
            return timer

        with (
            patch("listener.extract_current_paragraph", return_value="The section on screen."),
            patch("connector.send_check", return_value={"corrections": []}) as mock_send,
            patch("listener.threading.Timer", side_effect=_timer),
            patch("connector.note_on_pause", return_value=connector.NoModelCard()) as mock_note,
        ):
            listener.on_cursor_move(doc)
            assert len(made) == 1
            assert made[0].delay == listener.PAUSE_QUIET_S
            made[0].fn()

        mock_send.assert_called_once_with("The section on screen.", tier="fast")
        mock_note.assert_called_once_with(
            None,
            "The section on screen.",
            doc_key=listener.doc_key_for(doc),
        )

    def test_a_second_move_cancels_the_first_pause(self):
        doc = object()
        made: list[_FakeTimer] = []
        # on_cursor_move reads the paragraph twice: once for the fast check
        # and once for the text the pause will keep.
        seen = {"n": 0}
        sections = ["First section.", "Second section."]

        def _extract(_doc: object) -> str:
            text = sections[min(seen["n"] // 2, 1)]
            seen["n"] += 1
            return text

        def _timer(delay, fn, args=()):
            timer = _FakeTimer(delay, fn, args)
            made.append(timer)
            return timer

        with (
            patch("listener.extract_current_paragraph", side_effect=_extract),
            patch("connector.send_check", return_value={"corrections": []}),
            patch("listener.threading.Timer", side_effect=_timer),
            patch("connector.note_on_pause", return_value=connector.NoModelCard()) as mock_note,
        ):
            listener.on_cursor_move(doc)
            listener.on_cursor_move(doc)
            made[0].fn()
            made[1].fn()

        assert made[0].cancelled is True
        mock_note.assert_called_once_with(
            None,
            "Second section.",
            doc_key=listener.doc_key_for(doc),
        )

    def test_a_stored_note_is_not_asked_again(self):
        doc = object()
        key = listener.doc_key_for(doc)
        connector.note_on_pause(
            None,
            "Already noted.",
            model=lambda _text: {
                "voice": "plain",
                "tense": "present",
                "defined_term": "waldo",
            },
            is_tower=True,
            doc_key=key,
        )
        with (
            patch("listener.extract_current_paragraph", return_value="Still here."),
            patch("connector.send_check", return_value={"corrections": []}),
            patch("listener.threading.Timer") as mock_timer,
        ):
            listener.on_cursor_move(doc)
        mock_timer.assert_not_called()

    def test_smart_check_reuses_the_paused_document_key(self):
        doc = object()
        card = connector.NoModelCard(title="T", heading="H", names=())
        with (
            patch("listener.extract_current_paragraph", return_value="Paragraph text."),
            patch("listener.extract_card", return_value=card),
            patch("connector.send_check", return_value={"corrections": []}) as mock_send,
        ):
            listener.check_current_paragraph(doc, smart=True)
        assert mock_send.call_args.kwargs["doc_key"] == listener.doc_key_for(doc)
