"""Tests for the contextual rerank scorer (non-generative bigram LM)."""
import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "harness"))
from rerank_scorer import tokenize, build_bigram_lm, score_candidates


def test_tokenize_lowercases_and_splits():
    assert tokenize("The Weather is Nice!") == ["the", "weather", "is", "nice"]


def test_bigram_lm_returns_log_probs():
    logp, uni = build_bigram_lm(["the cat sat on the mat"])
    # log-prob of a seen bigram should be higher than an unseen one
    assert logp("<s>", "the") > logp("cat", "zzzzz")


def test_score_candidates_returns_sorted_desc():
    logp, _ = build_bigram_lm(["the weather is nice today",
                                "she has a tendency to overthink"])
    scores = score_candidates("The weather is definetly nice today.",
                              "definetly",
                              ["definitely", "defiantly", "definably"], logp)
    # returns a list of (candidate, score) sorted highest-first
    assert len(scores) == 3
    cands = [c for c, _ in scores]
    assert cands == sorted(cands, key=lambda c: dict(scores)[c], reverse=True)


def test_score_candidates_substitutes_correct_token():
    logp, _ = build_bigram_lm(["please separate the items into two groups"])
    scores = score_candidates("Please seperate the items.", "seperate",
                              ["separate", "serrate"], logp)
    # in a sentence about "items", "separate" should score higher than "serrate"
    by_cand = dict(scores)
    assert by_cand["separate"] > by_cand["serrate"]
