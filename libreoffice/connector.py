"""HTTP client for the Spells checker service (wrapper/server.py on :8765).

Used by the LibreOffice connector's event listener (libreoffice/listener.py)
to send a check for the current paragraph only, never the whole document.
Mirrors the wire format the Firefox extension already uses — see
extension/background.js (handleAnalyze → POST /analyze) and
extension/smart_worker.js (analyzeSmart → POST /smart):

    plain spelling/grammar:  POST /analyze  {text, tier, context_hint}
    smart check:             POST /smart    {text, context_hint}

context_hint is an existing Optional[str] field on wrapper.protocol.Request
(the dictionary and grammar backends accept it and ignore it today — see
wrapper/tier_router.py; only the smart backend reads it). The "no-model card"
(title, the heading above the paragraph, names already in the document — all
built client-side, no model call) rides in that same field as a JSON string,
and ONLY on a smart check.

send_check() is the single place that decides whether the card goes out, so
spelling/grammar can never read it even if a caller builds one by mistake:
the card argument is ignored outright for any tier other than "smart".

On a pause, note_on_pause() may add three short lines to that card: voice,
tense, and one defined term. The smart model is asked once and is given only
the section on screen — there is no parameter for the rest of the document.
Later smart checks reuse the stored lines and do not ask again. A machine
that is not the standard-tier desktop skips the note. The standard-tier desktop is the existing "standard"
hardware tier (wrapper/llama_backend.py); the constrained tier (a 4-core
low-power laptop class machine, under 6 GB RAM, or 4 or fewer CPUs) is not the standard-tier desktop.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

# Repo root (parent of this directory) carries logging_utils.py — same
# sys.path pattern wrapper/server.py and native_host/waldo_spells_host.py
# use to reach repo-root-level modules from a subdirectory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from logging_utils import WaldoSpellsLogger  # noqa: E402

logger = WaldoSpellsLogger("libreoffice.connector")

BASE_URL = "http://127.0.0.1:8765"
ANALYZE_URL = f"{BASE_URL}/analyze"
SMART_URL = f"{BASE_URL}/smart"

SMART_TIER = "smart"

_DEFAULT_DOC_KEY = "current"
_MAX_NOTE_LINE = 80

# Instruction only — the user message is the on-screen section and nothing else.
_NOTE_SYSTEM = (
    "Reply with JSON only: "
    '{"voice":"...","tense":"...","defined_term":"..."}. '
    "voice is the register, tense is the grammatical tense, "
    "defined_term is one term the section defines, or empty if none."
)


@dataclass(frozen=True)
class NoModelCard:
    """Document-level context: title, the heading above the current paragraph,
    and proper names already in the file, plus an optional idle note.

    The title, heading, and names are built with no model call. The idle note
    (voice, tense, one defined term) is added later by note_on_pause, once.
    Sent alongside a smart check only; spelling and grammar never read it.
    """

    title: str = ""
    heading: str = ""
    names: tuple[str, ...] = ()
    voice: str = ""
    tense: str = ""
    defined_term: str = ""

    def is_empty(self) -> bool:
        return not (
            self.title
            or self.heading
            or self.names
            or self.voice
            or self.tense
            or self.defined_term
        )

    def has_idle_note(self) -> bool:
        return bool(self.voice or self.tense or self.defined_term)

    def to_context_hint(self) -> str:
        """Serialize to the JSON string carried in the existing context_hint field.

        Idle-note lines are included only when the card actually has them, so a
        card that was never paused still serializes as title, heading, and names.
        """
        payload: dict[str, object] = {
            "title": self.title,
            "heading": self.heading,
            "names": list(self.names),
        }
        if self.has_idle_note():
            payload["voice"] = self.voice
            payload["tense"] = self.tense
            payload["defined_term"] = self.defined_term
        return json.dumps(payload)


@dataclass(frozen=True)
class IdleNote:
    """Three short lines the smart tier may store on the document card."""

    voice: str
    tense: str
    defined_term: str


# One stored idle note per document key. Written only by note_on_pause on the standard-tier desktop.
_IDLE_NOTES: dict[str, IdleNote] = {}


def clear_idle_notes() -> None:
    """Drop every stored idle note. Used when a document closes, and by tests."""
    _IDLE_NOTES.clear()


def drop_idle_note(doc_key: str = _DEFAULT_DOC_KEY) -> None:
    """Drop one document's idle note. The others stay."""
    _IDLE_NOTES.pop(doc_key, None)


def stored_idle_note(doc_key: str = _DEFAULT_DOC_KEY) -> Optional[IdleNote]:
    """Return the note already stored for this document, if a pause wrote one."""
    return _IDLE_NOTES.get(doc_key)


class ResendGuard:
    """Tracks the last-sent paragraph text so an unchanged paragraph is never
    resent after a keystroke or cursor move that didn't change it.
    """

    def __init__(self) -> None:
        self._last_sent: Optional[str] = None

    def should_send(self, paragraph_text: str) -> bool:
        """True when paragraph_text differs from what was last sent."""
        return paragraph_text != self._last_sent

    def mark_sent(self, paragraph_text: str) -> None:
        self._last_sent = paragraph_text

    def reset(self) -> None:
        self._last_sent = None


def _post(
    url: str, payload: dict[str, object], timeout: float = 5.0
) -> dict[str, object]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


def _short_line(value: object) -> str:
    """One line, collapsed whitespace, capped. Non-text becomes empty."""
    if not isinstance(value, str):
        return ""
    stripped = value.strip()
    if not stripped:
        return ""
    line = " ".join(stripped.splitlines()[0].split())
    if len(line) > _MAX_NOTE_LINE:
        line = line[:_MAX_NOTE_LINE].rstrip()
    return line


def _one_term(value: object) -> str:
    """A single defined term. A list contributes only its first entry."""
    if isinstance(value, (list, tuple)):
        value = value[0] if value else ""
    return _short_line(value)


def _coerce_note(value: object) -> Optional[IdleNote]:
    """Normalize a model result into one note, or None when it said nothing."""
    if isinstance(value, IdleNote):
        voice, tense, term = value.voice, value.tense, value.defined_term
    elif isinstance(value, dict):
        voice = value.get("voice", "")
        tense = value.get("tense", "")
        term = value.get("defined_term", value.get("term", ""))
    elif value is None:
        return None
    else:
        raise TypeError("idle note model must return IdleNote, a mapping, or None")
    note = IdleNote(
        voice=_short_line(voice), tense=_short_line(tense), defined_term=_one_term(term)
    )
    if not (note.voice or note.tense or note.defined_term):
        return None
    return note


def _with_note(card: Optional[NoModelCard], note: IdleNote) -> NoModelCard:
    base = card if card is not None else NoModelCard()
    return NoModelCard(
        title=base.title,
        heading=base.heading,
        names=base.names,
        voice=note.voice,
        tense=note.tense,
        defined_term=note.defined_term,
    )


def _without_note(card: Optional[NoModelCard]) -> NoModelCard:
    base = card if card is not None else NoModelCard()
    if not base.has_idle_note():
        return base
    return NoModelCard(title=base.title, heading=base.heading, names=base.names)


def _on_screen_text(section: object) -> str:
    """The section on screen. Does not read any other attribute of `section`."""
    if isinstance(section, str):
        return section
    reader = getattr(section, "section_on_screen", None)
    if not callable(reader):
        raise TypeError(
            "on-screen section must be a str or provide section_on_screen()"
        )
    text = reader()
    if not isinstance(text, str):
        raise TypeError("section_on_screen() must return str")
    return text


def _hardware_tier_label() -> str:
    """Existing smart-tier hardware label: 'standard' (desktop) or 'constrained'."""
    root = Path(__file__).resolve().parent.parent
    wrapper = str(root / "wrapper")
    if wrapper not in sys.path:
        sys.path.insert(0, wrapper)
    try:
        import llama_backend
    except ImportError as exc:
        logger.error(f"idle note skipped — hardware tier unavailable: {exc}")
        return "constrained"
    return llama_backend.get_hardware_tier_label()


def _machine_is_tower() -> bool:
    """True only for the standard-tier desktop (llama_backend's standard tier)."""
    return _hardware_tier_label() == "standard"


def _message_text(response: object) -> str:
    if not isinstance(response, dict):
        raise TypeError("smart note response was not a JSON object")
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("smart note response had no choices")
    first = choices[0]
    if not isinstance(first, dict):
        raise ValueError("smart note response choice was not an object")
    message = first.get("message")
    if not isinstance(message, dict):
        raise ValueError("smart note response had no message")
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("smart note response content was empty")
    return content


def _load_note_json(raw: str) -> dict[str, object]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise TypeError("idle note response was not a JSON object")
    return parsed


def _default_note_model(on_screen: str) -> object:
    """Ask the smart-tier llama-server. `on_screen` is the only document text sent."""
    host = os.environ.get("LLAMA_SERVER_HOST", "127.0.0.1")
    port = os.environ.get("LLAMA_SERVER_PORT", "8081")
    url = f"http://{host}:{port}/v1/chat/completions"
    payload: dict[str, object] = {
        "model": "qwen",
        "messages": [
            {"role": "system", "content": _NOTE_SYSTEM},
            {"role": "user", "content": on_screen},
        ],
        "temperature": 0.0,
        "max_tokens": 128,
        "response_format": {"type": "json_object"},
    }
    try:
        response = _post(url, payload, timeout=30.0)
        data = _load_note_json(_message_text(response))
    except (
        urllib.error.URLError,
        OSError,
        TimeoutError,
        ValueError,
        TypeError,
        KeyError,
    ) as exc:
        logger.error(
            f"idle note skipped — smart model unreachable: {exc}", exc_info=True
        )
        return None
    return data


def note_on_pause(
    card: Optional[NoModelCard],
    section: object,
    *,
    model: Optional[Callable[[str], object]] = None,
    is_tower: Optional[bool] = None,
    doc_key: str = _DEFAULT_DOC_KEY,
) -> NoModelCard:
    """Scripted pause: write voice, tense, and one defined term onto the card once.

    `section` is either the on-screen text or an object with
    section_on_screen(). The unseen rest of the document is not a parameter
    and is not read. The model callable receives that on-screen text only.

    A second call for the same document reuses the stored lines and does not
    call the model. When `is_tower` is omitted, the machine is classified with
    the existing smart-tier hardware gate; anything that is not the standard-tier desktop
    returns the card with no idle note and does not call the model.
    """
    tower = _machine_is_tower() if is_tower is None else is_tower
    if not tower:
        return _without_note(card)

    stored = _IDLE_NOTES.get(doc_key)
    if stored is not None:
        return _with_note(card, stored)

    text = _on_screen_text(section)
    if not text.strip():
        return card if card is not None else NoModelCard()

    ask = model if model is not None else _default_note_model
    note = _coerce_note(ask(text))
    if note is None:
        return card if card is not None else NoModelCard()

    _IDLE_NOTES[doc_key] = note
    logger.info("idle note stored on the document card")
    return _with_note(card, note)


def send_check(
    text: str,
    tier: str,
    card: Optional[NoModelCard] = None,
    doc_key: str = _DEFAULT_DOC_KEY,
) -> dict[str, object]:
    """Send exactly one paragraph's text to the Spells checker.

    Callers (listener.py) are responsible for passing only the current
    paragraph's text — this function never sees or sends the whole document.

    tier: "fast" | "better" | "smart". `card` is used only when
    tier == "smart"; for every other tier it is dropped before the request
    is built, so plain spelling/grammar checks never carry the no-model card
    or the idle note. A smart check reuses an idle note already stored for
    `doc_key` and does not call the note model.
    """
    if not isinstance(text, str) or not text.strip():
        return {"corrections": [], "error": None}

    if tier == SMART_TIER:
        stored = _IDLE_NOTES.get(doc_key)
        if stored is not None:
            card = _with_note(card, stored)
        context_hint = card.to_context_hint() if card and not card.is_empty() else None
        payload: dict[str, object] = {"text": text, "context_hint": context_hint}
        url = SMART_URL
    else:
        # Plain spelling/grammar: context_hint is always None here, regardless
        # of what the caller passed as `card` — the no-model card must never
        # reach these tiers.
        payload = {"text": text, "tier": tier, "context_hint": None}
        url = ANALYZE_URL

    had_card = tier == SMART_TIER and payload.get("context_hint") is not None
    try:
        response = _post(url, payload)
        logger.info(
            f"sent {tier} check — {len(text)}ch, card={'yes' if had_card else 'no'}"
        )
        return response
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as exc:
        logger.error(f"check failed — tier={tier}: {exc}", exc_info=True)
        return {"corrections": [], "error": "server_unreachable"}
