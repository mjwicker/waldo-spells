"""Tests for the phonetic candidate generator (T-SPELLS-CANDGEN-1)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import candgen


def test_collapse_key_folds_doubled_consonant():
    # "botting" -> "boting" (dedupe) -> vowel fold -> same shape as booting.
    assert candgen.collapse_key("botting") == candgen.collapse_key("booting")


def test_collapse_key_folds_different_vowels_in_a_run():
    # "ea" (read) and "oa" (road) are each a single, differently-spelled
    # vowel run; both fold to the same one-symbol "V" placeholder.
    assert candgen.collapse_key("read") == candgen.collapse_key("road")


def test_collapse_key_is_length_stable_across_which_letter_doubles():
    # The whole point: doubling the consonant vs. doubling the vowel
    # produces the identical key.
    assert candgen.collapse_key("botting") == "bVtVng"
    assert candgen.collapse_key("booting") == "bVtVng"


def test_dedupe_key_preserves_vowel_identity():
    # dedupe_key removes doubling but NOT vowel identity — batting and
    # botting must NOT share a dedupe_key, unlike their shared collapse_key.
    assert candgen.dedupe_key("botting") == candgen.dedupe_key("booting")
    assert candgen.dedupe_key("botting") != candgen.dedupe_key("batting")


def test_damerau_levenshtein_scores_transposition_as_one_edit():
    # Adjacent swap: "ab" -> "ba" is 1 transposition, not 2 substitutions.
    assert candgen.damerau_levenshtein("ab", "ba") == 1
    assert candgen.damerau_levenshtein("same", "same") == 0


def test_damerau_levenshtein_handles_maintanacne_class_typo():
    # maintanacne -> maintenance needs transposition awareness per the task
    # Notes; plain Levenshtein would score this higher than the true edit
    # count.
    dl = candgen.damerau_levenshtein("maintanacne", "maintenance")
    assert dl <= 3


def test_phonetic_index_finds_doubled_letter_ambiguity():
    idx = candgen.PhoneticIndex()
    idx.build(["booting", "boot", "botting", "boat"])
    hits = idx.lookup("botting")
    assert "booting" in hits
    assert "botting" not in hits  # never suggests the input back to itself


def test_generate_candidates_ranks_true_doubling_match_first():
    idx = candgen.PhoneticIndex()
    idx.build(["booting", "batting", "betting", "boating", "bolting", "botting"])
    ranked = candgen.generate_candidates("botting", idx)
    # booting shares a dedupe_key with botting (only the doubled letter
    # differs); the others are same collapse-key distance-1 words that
    # differ in more than just doubling, so booting must rank first.
    assert ranked[0] == "booting"


def test_generate_candidates_empty_when_no_hits():
    idx = candgen.PhoneticIndex()
    idx.build(["completely", "unrelated", "words"])
    assert candgen.generate_candidates("zzzzqqqq", idx) == []


def test_rank_candidates_prefers_hunspell_order_on_ties():
    # When two candidates are equidistant on both phonetic keys, a
    # candidate present in prefer_order (Hunspell's own suggestions) must
    # win over one that is not — this is what stops the phonetic index's
    # generic short-word noise from displacing a correct Hunspell answer
    # (the real taht/twords regression found while building the harness).
    ranked = candgen.rank_candidates(
        "taht", ["tact", "that", "taft"], limit=5, prefer_order=["that", "tat", "tart"]
    )
    assert ranked[0] == "that"


def test_rank_candidates_deduplicates_case_insensitively():
    ranked = candgen.rank_candidates("wrold", ["World", "world", "word"], limit=5)
    assert len(ranked) == 2


def test_get_default_index_is_cached_singleton():
    first = candgen.get_default_index()
    second = candgen.get_default_index()
    assert first is second
