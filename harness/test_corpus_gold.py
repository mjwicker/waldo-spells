"""Builtin gold spans cover the word they name, and the replacement is emit-able."""

import json
from pathlib import Path

CORPUS = Path(__file__).parent / "corpus.jsonl"


def _items():
    return [json.loads(line) for line in CORPUS.read_text().splitlines() if line.strip()]


def test_every_gold_span_covers_its_word():
    for item in _items():
        text = item["text"]
        for corr in item["expected_corrections"]:
            slice_ = text[corr["start"]:corr["end"]]
            assert slice_ == corr["original"], item["id"]
            assert "(" not in corr["correction"], item["id"]


def test_question_marks_and_possessive_are_listed():
    by_id = {item["id"]: item for item in _items()}
    email = by_id["email_005"]["expected_corrections"]
    assert email == [{
        "start": email[0]["start"],
        "end": email[0]["end"],
        "original": "difference.",
        "correction": "difference?",
        "type": "grammar",
    }]
    slack = by_id["slack_007"]["expected_corrections"]
    assert any(c["original"] == "now." and c["correction"] == "now?" for c in slack)
    teams = by_id["slack_006"]["expected_corrections"]
    assert any(c["original"] == "teams" and c["correction"] == "teams'" for c in teams)
    assert by_id["ai_chat_003"]["expected_corrections"] == []
    assert "skip_tiers" not in by_id["ai_chat_003"]
