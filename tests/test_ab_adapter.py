"""Tests for ab_adapter.py (T-AB-ADAPTER-SPELLS-1). No network, no model call:
the harness run_one is replaced by a stub returning RunResult objects."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ab_adapter  # noqa: E402

ITEMS = [
    {"id": "a", "input_type": "email", "text": "teh cat",
     "expected_corrections": [{"start": 0, "end": 3, "original": "teh", "correction": "the", "type": "spelling"}],
     "should_skip": False},
    {"id": "b", "input_type": "email", "text": "fine text", "expected_corrections": [], "should_skip": False},
    {"id": "c", "input_type": "email", "text": "skipped", "expected_corrections": [], "should_skip": True},
]


def _result(item_dict, tier, corrections, available=True):
    from runner import RunResult
    return RunResult(
        item_id=item_dict["id"], tier=tier, input_type="email", latency_ms=10.0,
        corrections=corrections, expected=item_dict["expected_corrections"],
        error=None if available else f"tier_unavailable: {tier}", available=available,
    )


HIT = {"start": 0, "end": 3, "original": "teh", "correction": "the", "type": "spelling", "suggestions": ["the"]}
MISS = {"start": 5, "end": 8, "original": "cat", "correction": "dog", "type": "spelling", "suggestions": ["dog"]}


def _stub(by_tier):
    def run(item_dict, tier):
        spec = by_tier[tier]
        if spec is None:
            return _result(item_dict, tier, [], available=False)
        return _result(item_dict, tier, spec.get(item_dict["id"], []))
    return run


@pytest.fixture
def corpus(tmp_path):
    path = tmp_path / "corpus.jsonl"
    path.write_text("\n".join(json.dumps(i) for i in ITEMS) + "\n")
    return path


def test_spec_has_f1_primary_first():
    assert ab_adapter.SPEC["metrics"][0] == "f1"
    assert {"project", "metrics", "unit", "split"} <= set(ab_adapter.SPEC)


def test_load_data_drops_skipped_and_honours_limit(corpus, monkeypatch):
    data = ab_adapter.load_data(ab_adapter.SPLIT_NAME, corpus_path=corpus)
    assert [i["id"] for i in data["items"]] == ["a", "b"]
    monkeypatch.setenv(ab_adapter.LIMIT_ENV, "1")
    assert len(ab_adapter.load_data(ab_adapter.SPLIT_NAME, corpus_path=corpus)["items"]) == 1
    with pytest.raises(ValueError):
        ab_adapter.load_data("nope", corpus_path=corpus)


def test_summarize_returns_every_spec_metric(corpus, monkeypatch):
    monkeypatch.setattr(ab_adapter, "_run_one", _stub({"smart": {"a": [HIT]}, "better": {"a": [HIT], "b": [MISS]}}))
    data = ab_adapter.load_data(ab_adapter.SPLIT_NAME, corpus_path=corpus)
    smart = list(ab_adapter.run_arm({"tier": "smart"}, 0, data))
    better = list(ab_adapter.run_arm({"tier": "better"}, 0, data))
    assert [r["unit"] for r in smart] == [r["unit"] for r in better] == ["a", "b"]
    s = ab_adapter.summarize(smart)
    for metric in ab_adapter.SPEC["metrics"]:
        assert metric in s
    assert s["f1"] == 1.0 and s["fp_rate"] == 0.0  # b is a true negative, no fp
    b = ab_adapter.summarize(better)
    assert b["precision"] == 0.5 and b["recall"] == 1.0
    assert b["f1"] == pytest.approx(2 * 0.5 * 1.0 / 1.5)
    assert b["fp_rate"] == 1.0  # one fp, no tn


def test_pooled_f1_matches_harness_gate(corpus, monkeypatch):
    from metrics import f1
    stub = _stub({"smart": {"a": [HIT], "b": [MISS]}})
    monkeypatch.setattr(ab_adapter, "_run_one", stub)
    data = ab_adapter.load_data(ab_adapter.SPLIT_NAME, corpus_path=corpus)
    records = list(ab_adapter.run_arm({"tier": "smart"}, 0, data))
    gate = f1([stub(i, "smart") for i in data["items"]])
    assert ab_adapter.summarize(records)["f1"] == pytest.approx(gate)


def test_unavailable_tier_raises_and_bad_arm_rejected(corpus, monkeypatch):
    monkeypatch.setattr(ab_adapter, "_run_one", _stub({"smart": None}))
    data = ab_adapter.load_data(ab_adapter.SPLIT_NAME, corpus_path=corpus)
    with pytest.raises(RuntimeError):
        list(ab_adapter.run_arm({"tier": "smart"}, 0, data))
    with pytest.raises(ValueError):
        ab_adapter.resolve_arm({"tier": "nope"})
    with pytest.raises(ValueError):
        ab_adapter.resolve_arm({"tier": "smart", "extra": 1})
    partial = [{"unit": "a", "available": False, "error": "x"}]
    assert ab_adapter.summarize(partial)["items_scored"] == 0
