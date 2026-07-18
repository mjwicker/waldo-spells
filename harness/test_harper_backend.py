"""Unit tests for harness/harper_backend (Harper peer tier)."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

import harper_backend


def test_is_available_false_when_missing():
    with patch.object(harper_backend, "_cli_path", return_value=None):
        assert harper_backend.is_available() is False


def test_parse_suggestion_strips_replace_with():
    assert harper_backend._parse_suggestion('Replace with: “a”') == "a"
    assert harper_backend._parse_suggestion('Replace with: "the"') == "the"


def test_lints_to_corrections_maps_span():
    text = "This is an test."
    lints = [
        {
            "rule": "AnA",
            "kind": "Miscellaneous",
            "span": {"char_start": 8, "char_end": 10},
            "message": "Incorrect indefinite article.",
            "suggestions": ['Replace with: “a”'],
            "matched_text": "an",
        }
    ]
    corrs = harper_backend._lints_to_corrections(text, lints)
    assert len(corrs) == 1
    c = corrs[0]
    assert c.start == 8 and c.end == 10
    assert c.original == "an"
    assert c.suggestions[0] == "a"
    assert c.type == "grammar"


def test_lint_json_parses_cli_stdout():
    payload = [
        {
            "file": "<text>",
            "lint_count": 1,
            "lints": [
                {
                    "rule": "AnA",
                    "kind": "Miscellaneous",
                    "span": {"char_start": 8, "char_end": 10},
                    "message": "Incorrect indefinite article.",
                    "suggestions": ['Replace with: “a”'],
                    "matched_text": "an",
                }
            ],
        }
    ]

    class _Proc:
        returncode = 1
        stdout = json.dumps(payload)
        stderr = ""

    with patch.object(harper_backend, "_cli_path", return_value=harper_backend._DEFAULT_CLI), \
         patch("harper_backend.subprocess.run", return_value=_Proc()):
        lints = harper_backend.lint_json("This is an test.")
    assert len(lints) == 1
    assert lints[0]["rule"] == "AnA"


@pytest.mark.skipif(not harper_backend.is_available(), reason="harper-cli not installed")
def test_live_cli_finds_an_a():
    corrs = harper_backend.correct("This is an test.")
    assert any(c.original.lower() == "an" for c in corrs)
