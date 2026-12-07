"""Fast tier: spell-check backend via pyenchant (wraps system hunspell/nuspell dicts)."""

import re

import candgen
from protocol import Correction

from logging_utils import WaldoSpellsLogger

logger = WaldoSpellsLogger("nuspell_backend")

_SUGGESTION_LIMIT = 5


def is_available() -> bool:
    """Check if enchant + en_US dictionary is available."""
    try:
        import enchant
        return enchant.dict_exists("en_US")
    except ImportError:
        return False


def _merge_candidates(token: str, phonetic_hits: list[str], hunspell_suggestions: list[str],
                       limit: int = _SUGGESTION_LIMIT) -> list[str]:
    """Combine the phonetic-generator hits with Hunspell's own suggestions
    and rank the pool together (candgen.rank_candidates).

    Ranking the union — rather than always putting phonetic hits first —
    matters because the phonetic index only knows the words in its own
    source list: when candgen finds *some* hits but the true gold word
    isn't in that list (e.g. "realunch" -> "relaunch", a word Hunspell's
    affix rules recognize but the flat system word list this index is
    built from does not contain), blindly preferring candgen's hits would
    push the correct Hunspell suggestion out of the top-5 entirely. Ranking
    together lets whichever source found the closer match win.

    When candgen has no hits at all, ranking the Hunspell-only pool is a
    no-op reordering that keeps Hunspell's own top suggestions, satisfying
    risk_flags: keep Hunspell order as fallback when the generator has no
    hit.
    """
    if not phonetic_hits:
        # No candgen hit at all: Hunspell's own order stands, untouched
        # (risk_flags: keep Hunspell order as fallback).
        return list(dict.fromkeys(hunspell_suggestions))[:limit]
    # Hunspell's suggestions go first in the pool so its casing (e.g.
    # "Hello") wins the case-insensitive dedup in rank_candidates over the
    # phonetic index's lowercase-only system-word-list casing ("hello") —
    # ranking order itself is unaffected, since rank_candidates re-sorts
    # the whole pool by distance regardless of input order.
    pool = list(dict.fromkeys(list(hunspell_suggestions) + list(phonetic_hits)))
    return candgen.rank_candidates(token, pool, limit=limit, prefer_order=hunspell_suggestions)


def correct(text: str, context_hint: str | None = None) -> list[Correction]:
    """
    Spell-check text using system hunspell dictionaries via pyenchant, with
    phonetic-generator candidates (candgen.py) merged ahead of Hunspell's own
    suggestions to catch doubled-letter / vowel-run misses.

    context_hint is accepted but unused — Fast tier is dictionary-only.
    Production may swap to native nuspell binding for sub-5ms latency.
    """
    import enchant
    d = enchant.Dict("en_US")
    corrections = []

    for match in re.finditer(r"\b[\w']+\b", text):
        token = match.group()
        if not d.check(token):
            hunspell_suggestions = d.suggest(token)[:_SUGGESTION_LIMIT]
            try:
                phonetic_hits = candgen.generate_candidates(token)
            except Exception:
                logger.error(f"candgen lookup failed for {token!r}", exc_info=True)
                phonetic_hits = []
            corrections.append(Correction(
                start=match.start(),
                end=match.end(),
                original=token,
                suggestions=_merge_candidates(token, phonetic_hits, hunspell_suggestions),
                type="spelling",
            ))

    return corrections
