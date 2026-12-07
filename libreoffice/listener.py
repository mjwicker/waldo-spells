"""LibreOffice Writer event glue — attaches a paragraph-change listener and
drives connector.py.

This module is the only place that touches the LibreOffice UNO (Universal
Network Objects) API. The request-building / resend-guard logic it calls
into (connector.py) has no UNO dependency and is unit-tested in isolation;
this file cannot be — it needs a running soffice process with a document
open, which this environment does not have. See the cycle report's Issues
section for what's verified vs. what's a registered-but-unexercised stub.

Entry points registered by Jobs.xcu:
  attach_listener_job(event)  — fires on the global OnViewCreated event,
                                 attaches a ParagraphSelectionListener to the
                                 newly opened Writer document.
  smart_check_job(event)      — fires from the Tools-menu "Waldo Spells:
                                 Smart Check" entry, sends the current
                                 paragraph plus the no-model card.

UNO imports are optional at module import time so this file can still be
imported (and its pure-Python helpers exercised) outside a LibreOffice
process, e.g. for the wiring check and any test that stubs the `doc` object.
"""

from __future__ import annotations

import re
import sys
import threading
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connector  # noqa: E402  # pyright: ignore[reportImplicitRelativeImport]

try:
    import unohelper  # pyright: ignore[reportMissingImports]
    from com.sun.star.view import XSelectionChangeListener  # pyright: ignore[reportMissingImports]

    _has_uno = True
except ImportError:  # pragma: no cover — expected outside a LibreOffice process
    unohelper = None  # type: ignore[assignment]
    XSelectionChangeListener = object  # type: ignore[assignment]
    _has_uno = False

# Heuristic name finder: a capitalized word not immediately preceded by
# sentence-ending punctuation + space (so sentence-initial words are mostly
# excluded). Good enough for a "no model" card — this is explicitly not NLP,
# per the Phase 3 notes ("a short card the plugin builds with no model").
_NAME_RE = re.compile(r"(?<![.!?]\s)\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\b")
_MAX_NAMES = 20

# One ResendGuard + title/heading cache per open document (keyed by id(doc)).
_GUARDS: dict[int, connector.ResendGuard] = {}

# Quiet gap that counts as a pause. The cursor callback only remembers the
# paragraph; the note itself runs after this delay, off the LibreOffice thread.
PAUSE_QUIET_S = 1.0
_PAUSE_TIMERS: dict[str, threading.Timer] = {}
_PAUSE_LOCK = threading.Lock()


def doc_key_for(doc) -> str:
    """Stable-for-this-process key so two open documents do not share one note."""
    return f"doc-{id(doc)}"


def record_pause(doc_key: str, text: str) -> None:
    """The cursor has been still. Store one idle note from this section only.

    `text` is the paragraph that was on screen when the pause began. This
    function does not read the document.
    """
    connector.note_on_pause(None, text, doc_key=doc_key)


def cancel_pause_note(doc_key: str) -> None:
    """Drop a pending pause so a closed document does not note itself later."""
    with _PAUSE_LOCK:
        previous = _PAUSE_TIMERS.pop(doc_key, None)
    if previous is not None:
        previous.cancel()


def schedule_pause_note(doc_key: str, text: str, *, delay_s: float = PAUSE_QUIET_S) -> None:
    """Arm one idle note. A newer cursor move cancels the previous arming.

    A document that already has a note is left alone, so the model is not
    asked again. A blank section cancels any pending note and does not arm one.
    """
    if connector.stored_idle_note(doc_key) is not None:
        cancel_pause_note(doc_key)
        return
    if not isinstance(text, str) or not text.strip():
        cancel_pause_note(doc_key)
        return

    cancel_pause_note(doc_key)
    holder: dict[str, threading.Timer] = {}

    def _fire() -> None:
        with _PAUSE_LOCK:
            if _PAUSE_TIMERS.get(doc_key) is not holder.get("timer"):
                return
            _PAUSE_TIMERS.pop(doc_key, None)
        try:
            record_pause(doc_key, text)
        except Exception as exc:  # the timer must not kill the editor process
            connector.logger.error(f"pause note failed: {exc}", exc_info=True)

    timer = threading.Timer(delay_s, _fire)
    timer.daemon = True
    holder["timer"] = timer
    with _PAUSE_LOCK:
        _PAUSE_TIMERS[doc_key] = timer
    timer.start()


def on_cursor_move(doc) -> None:
    """Fast spelling check now. Arm the idle note for when the cursor stays still.

    The note receives the current paragraph only. The fast check does not
    become a smart check.
    """
    check_current_paragraph(doc, smart=False)
    schedule_pause_note(doc_key_for(doc), extract_current_paragraph(doc))


def extract_current_paragraph(doc) -> str:
    """Return the text of the paragraph the view cursor is currently in."""
    controller = doc.getCurrentController()
    view_cursor = controller.getViewCursor()
    para_cursor = view_cursor.getText().createTextCursorByRange(view_cursor.getStart())
    para_cursor.gotoStartOfParagraph(False)
    para_cursor.gotoEndOfParagraph(True)
    return para_cursor.getString()


def _iter_preceding_paragraphs(doc, view_cursor):
    """Yield (text, style_name) for paragraphs from the cursor backward to
    the start of the document.
    """
    enum = doc.getText().createEnumeration()
    paragraphs = []
    while enum.hasMoreElements():
        para = enum.nextElement()
        if para.supportsService("com.sun.star.text.Paragraph"):
            paragraphs.append(para)
    # Walk backward from whichever paragraph currently holds the cursor.
    cursor_text = extract_current_paragraph(doc)
    cut = len(paragraphs)
    for i, para in enumerate(paragraphs):
        if para.getString() == cursor_text:
            cut = i
            break
    for para in reversed(paragraphs[: cut + 1]):
        yield para.getString(), getattr(para, "ParaStyleName", "")


def extract_card(doc) -> connector.NoModelCard:
    """Build the no-model card: document title, nearest heading above the
    current paragraph, and proper names already in the document. No model
    call is made here — see connector.NoModelCard.
    """
    title = ""
    try:
        props = doc.getDocumentProperties()
        title = props.Title or ""
    except AttributeError:
        pass
    if not title:
        try:
            title = Path(doc.getURL()).stem
        except (AttributeError, ValueError):
            title = ""

    heading = ""
    all_text: list[str] = []
    controller = doc.getCurrentController()
    for text, style in _iter_preceding_paragraphs(doc, controller.getViewCursor()):
        all_text.append(text)
        if not heading and style.startswith("Heading"):
            heading = text

    names: list[str] = []
    seen = set()
    for text in all_text:
        for match in _NAME_RE.findall(text):
            if match not in seen:
                seen.add(match)
                names.append(match)
            if len(names) >= _MAX_NAMES:
                break
        if len(names) >= _MAX_NAMES:
            break

    return connector.NoModelCard(title=title, heading=heading, names=tuple(names))


def _guard_for(doc) -> connector.ResendGuard:
    key = id(doc)
    guard = _GUARDS.get(key)
    if guard is None:
        guard = connector.ResendGuard()
        _GUARDS[key] = guard
    return guard


def check_current_paragraph(doc, *, smart: bool = False) -> Optional[dict[str, object]]:
    """Core trigger logic, independent of how it was invoked.

    Extracts the current paragraph, applies the resend guard, and (only on
    a smart check) attaches the no-model card. Returns None when the resend
    guard suppressed the send, so callers can tell "nothing changed" apart
    from "server returned nothing".
    """
    text = extract_current_paragraph(doc)
    guard = _guard_for(doc)
    if not guard.should_send(text):
        return None

    if smart:
        card = extract_card(doc)
        result = connector.send_check(
            text,
            tier=connector.SMART_TIER,
            card=card,
            doc_key=doc_key_for(doc),
        )
    else:
        result = connector.send_check(text, tier="fast")

    guard.mark_sent(text)
    return result


if _has_uno:

    class ParagraphSelectionListener(
        unohelper.Base,  # type: ignore[misc]  # pyright: ignore[reportOptionalMemberAccess, reportGeneralTypeIssues, reportUntypedBaseClass]
        XSelectionChangeListener,  # type: ignore[misc]  # pyright: ignore[reportGeneralTypeIssues]
    ):
        """Fires on cursor movement / selection change in a Writer document.

        Registered per-document by attach_listener_job(). Each call checks
        the current paragraph and sends a plain (fast-tier) check through
        the resend guard. The smart spelling check stays a deliberate Tools
        menu action (see smart_check_job). A one-second quiet gap arms the
        idle card note from that same paragraph, and does not send the rest
        of the document.
        """

        def __init__(self, doc) -> None:  # pyright: ignore[reportMissingSuperCall]
            unohelper.Base.__init__(self)  # pyright: ignore[reportOptionalMemberAccess]
            self._doc = doc

        def disposing(self, _event) -> None:
            key = doc_key_for(self._doc)
            _GUARDS.pop(id(self._doc), None)
            cancel_pause_note(key)
            connector.drop_idle_note(key)

        def selectionChanged(self, _event) -> None:
            try:
                on_cursor_move(self._doc)
            except Exception as exc:  # UNO callbacks must not raise back into soffice
                connector.logger.error(f"selectionChanged handler failed: {exc}", exc_info=True)

    def attach_listener_job(event) -> None:
        """Jobs.xcu entry point for the global OnViewCreated event."""
        doc = event.Source
        controller = doc.getCurrentController()
        controller.addSelectionChangeListener(ParagraphSelectionListener(doc))
        connector.logger.info("attached ParagraphSelectionListener to new view")

    def smart_check_job(event) -> None:
        """Jobs.xcu entry point for the Tools-menu 'Smart Check' command."""
        doc = event.Source
        try:
            check_current_paragraph(doc, smart=True)
        except Exception as exc:
            connector.logger.error(f"smart_check_job failed: {exc}", exc_info=True)

    g_ImplementationHelper = unohelper.ImplementationHelper()  # pyright: ignore[reportOptionalMemberAccess]
