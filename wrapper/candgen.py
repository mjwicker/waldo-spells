"""Phonetic candidate generator for the Fast tier.

Fixes doubled-letter / vowel-run misspellings that plain Hunspell edit-distance
suggestions miss (the `botting -> booting`-class failure): "double the wrong
letter" and "double the wrong vowel" land in different edit-distance
neighborhoods even though both are one keystroke away from the intended word.

Method (SymSpell-style shared-deletions lookup, applied to a normalized key
instead of raw letters):
  1. Collapse each dictionary word to a phonetic key — runs of the same
     letter fold to one instance, and runs of vowels (a/e/i/o/u/y) fold to a
     single symbol regardless of which vowels they contain. This makes
     "botting" and "booting" collapse to the identical key, so the
     ambiguity is resolved at index-build time instead of at lookup time.
  2. Precompute every key's 2-deletion variants once (one-time build) and
     index variant -> set of words that produced it.
  3. To look up a misspelling, collapse it the same way, generate its own
     2-deletion variants, and union the index hits. Damerau-Levenshtein
     (transposition-aware, NOT plain Levenshtein) ranks the hits, since some
     of the same prototype's failures (maintanacne -> maintenance,
     scarpping -> scraping) are adjacent-transposition typos that plain
     Levenshtein scores identically to a substitution.

No LLM/ML model anywhere in this module — it is pure normalization + lookup
+ edit distance, matching the Do-not constraint on the candidate path.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass, field

from logging_utils import WaldoSpellsLogger

logger = WaldoSpellsLogger("candgen")

_VOWELS = frozenset("aeiouy")
MAX_DELETIONS = 2

# Candidate locations for a plain (already-inflected) word list to build the
# phonetic index from. Hunspell's own .dic files use affix-compressed stems
# (require affix expansion to get real words), so a flat system word list is
# the simpler, already-expanded source. Fall back gracefully if none exist —
# nuspell_backend then just gets zero candgen hits and Hunspell order stands.
_WORD_LIST_PATHS = (
    "/usr/share/dict/american-english",
    "/usr/share/dict/words",
)


def dedupe_key(word: str) -> str:
    """Collapse only consecutive identical letters (no vowel-identity
    folding) — keeps "which vowel" information that collapse_key discards.

    This is the ranking-time counterpart to collapse_key: two words that
    differ *only* in which letter got doubled (booting/botting: "oo" vs
    "tt") land on the identical dedupe_key ("boting"), while two words that
    are simply different words sharing the same collapse_key (e.g.
    batting/betting also collapse to botting's coarse key) do NOT share a
    dedupe_key, because the vowel identity (a vs e vs o) still differs.
    Using this as the primary ranking signal is what separates the genuine
    doubled-letter candidate from same-distance unrelated words.
    """
    word = word.lower()
    deduped: list[str] = []
    for ch in word:
        if not deduped or deduped[-1] != ch:
            deduped.append(ch)
    return "".join(deduped)


def collapse_key(word: str) -> str:
    """Normalize a word to its phonetic key.

    Step 1 collapses consecutive identical letters to one instance (handles
    doubled consonants and doubled vowels the same way). Step 2 then folds
    any remaining run of vowels (post-dedup, so it only fires on adjacent
    *different* vowels, e.g. "ea" or "io") to a single 'V' symbol. The result
    is that "botting" and "booting" — doubling different letters to reach
    neighboring valid clusters — collapse to the same key.
    """
    word = word.lower()
    deduped: list[str] = []
    for ch in word:
        if not deduped or deduped[-1] != ch:
            deduped.append(ch)
    key: list[str] = []
    for ch in deduped:
        if ch in _VOWELS:
            if key and key[-1] == "V":
                continue
            key.append("V")
        else:
            key.append(ch)
    return "".join(key)


def _deletions(key: str, max_deletions: int) -> set[str]:
    """Every string reachable by deleting up to max_deletions characters
    from key, including key itself (0 deletions)."""
    variants = {key}
    frontier = {key}
    for _ in range(max_deletions):
        nxt: set[str] = set()
        for s in frontier:
            for i in range(len(s)):
                nxt.add(s[:i] + s[i + 1:])
        nxt -= variants
        if not nxt:
            break
        variants |= nxt
        frontier = nxt
    return variants


def damerau_levenshtein(a: str, b: str) -> int:
    """Transposition-aware edit distance (optimal string alignment variant).

    Plain Levenshtein treats "ac" -> "ca" as a substitution + substitution
    (cost 2) or delete+insert; it never scores an adjacent swap as one edit,
    which is exactly the shape of maintanacne -> maintenance and
    scarpping -> scraping.
    """
    la, lb = len(a), len(b)
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(
                d[i - 1][j] + 1,
                d[i][j - 1] + 1,
                d[i - 1][j - 1] + cost,
            )
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + cost)
    return d[la][lb]


@dataclass
class PhoneticIndex:
    """Shared-deletions index from collapsed dictionary-word keys to the
    words that produced them. Build once, reuse for every lookup — the
    prototype measured an ~8s build for 2M entries; this repo's system word
    list is two orders of magnitude smaller, so the build cost here is a
    small fraction of that."""

    max_deletions: int = MAX_DELETIONS
    _index: dict[str, set[str]] = field(default_factory=dict)
    built: bool = False
    word_count: int = 0

    def build(self, words: Iterable[str]) -> None:
        seen: set[str] = set()
        for word in words:
            w = word.strip().lower()
            if not w or not w.isalpha() or w in seen:
                continue
            seen.add(w)
            key = collapse_key(w)
            for variant in _deletions(key, self.max_deletions):
                self._index.setdefault(variant, set()).add(w)
        self.word_count = len(seen)
        self.built = True

    def lookup(self, word: str) -> set[str]:
        """Return the set of dictionary words whose collapsed key shares a
        deletion variant with `word`'s own collapsed key."""
        if not self.built:
            return set()
        key = collapse_key(word)
        hits: set[str] = set()
        for variant in _deletions(key, self.max_deletions):
            hits |= self._index.get(variant, set())
        hits.discard(word.lower())
        return hits


_default_index: PhoneticIndex | None = None


def _load_word_list() -> list[str]:
    for path in _WORD_LIST_PATHS:
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    return f.read().splitlines()
            except OSError:
                logger.error(f"failed reading word list at {path}", exc_info=True)
                continue
    logger.warning("no system word list found for candgen; phonetic index is empty")
    return []


def get_default_index() -> PhoneticIndex:
    """Lazily build (once) and cache the module-level phonetic index built
    from this machine's system word list."""
    global _default_index
    if _default_index is None:
        idx = PhoneticIndex()
        idx.build(_load_word_list())
        _default_index = idx
    return _default_index


def rank_candidates(word: str, candidates: Iterable[str], limit: int = 5,
                     prefer_order: list[str] | None = None) -> list[str]:
    """Rank an arbitrary pool of candidate words against `word`.

    Primary key: dedupe_key distance — 0 when the two words differ only in
    *which* letter got doubled (the exact ambiguity this generator exists to
    resolve). Secondary key: raw-letter Damerau-Levenshtein distance, for
    candidates that tie on dedupe_key.

    Tertiary key: `prefer_order` (typically Hunspell's own suggestion list).
    A word's own edit-distance-based ranking is often *not* the best guide
    once you get past the doubled-letter class this generator targets —
    Hunspell's suggest() already folds in phonetic and frequency signal we
    don't have. When several candidates tie on both distance keys (common
    for short, common words like "taht" or "twords", which have no
    doubling to disambiguate and so gain nothing from the phonetic index),
    a candidate Hunspell already ranked highly should win the tie over an
    arbitrary phonetic-index word Hunspell never suggested at all — that is
    what keeps a real ambiguity fix (booting for botting) from also
    regressing plain typos the baseline already handled correctly. Final
    tiebreak: alphabetical, for determinism.

    Shared by generate_candidates (ranking the phonetic index's own hits,
    no prefer_order) and by nuspell_backend / candgen_bench (ranking the
    combined Hunspell + phonetic pool, prefer_order=hunspell_suggestions).
    """
    word_lc = word.lower()
    seen = set()
    pool = []
    for c in candidates:
        lc = c.lower()
        if lc == word_lc or lc in seen:
            continue
        seen.add(lc)
        pool.append(c)

    hunspell_rank = {w.lower(): i for i, w in enumerate(prefer_order or [])}

    def sort_key(w: str):
        lw = w.lower()
        return (
            damerau_levenshtein(dedupe_key(word_lc), dedupe_key(lw)),
            damerau_levenshtein(word_lc, lw),
            hunspell_rank.get(lw, len(hunspell_rank) + 1),
            lw,
        )

    return sorted(pool, key=sort_key)[:limit]


def generate_candidates(
    word: str, index: PhoneticIndex | None = None, limit: int = 5
) -> list[str]:
    """Return up to `limit` dictionary-word candidates for `word` from the
    phonetic index alone, ranked by rank_candidates."""
    idx = index if index is not None else get_default_index()
    hits = idx.lookup(word)
    if not hits:
        return []
    return rank_candidates(word, hits, limit=limit)
