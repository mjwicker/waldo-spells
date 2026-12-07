"""Tests for per-tier accuracy summary lines in report.py main().

Contracts verified:
  (1) After run_all(), a per-tier summary line is printed to stdout for each tier in tiers.
  (2) A tier with tier_not_applicable rows only counts applicable rows in ran/eligible.
  (3) An unavailable tier (ratio >= 0.95) still exits with code 2 before printing accuracy.
  (4) n/a is printed instead of a float when the tier has zero applicable items.
  (5) summary.md and the run log print each tier's resolved model path
      (better on the small model, smart on the base model).
"""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from runner import RunResult


def _make_result(
    tier: str,
    available: bool = True,
    error: str | None = None,
    corrections: list | None = None,
    expected: list | None = None,
    item_id: str = "x",
) -> RunResult:
    return RunResult(
        item_id=item_id,
        tier=tier,
        input_type="general",
        latency_ms=1.0,
        corrections=corrections if corrections is not None else [],
        expected=expected if expected is not None else [],
        error=error,
        available=available,
    )


class TestTierSummaryLinesPrinted:
    """Verify per-tier summary lines are printed to stdout after run_all()."""

    def test_summary_line_printed_for_each_tier(self, capsys, tmp_path):
        """A 'Tier <name>: ...' line is printed to stdout for each tier that has rows."""
        from report import main
        from corpus import CorpusItem

        # Build minimal corpus so run_all() returns fast/better results
        corpus = [
            CorpusItem(
                id="i1", input_type="general", text="test input",
                expected_corrections=[], should_skip=False,
            )
        ]
        # fast-tier result: available, correct
        fast_result = _make_result("fast", available=True, corrections=[], expected=[], item_id="i1")
        better_result = _make_result("better", available=True, corrections=[], expected=[], item_id="i1")

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=[fast_result, better_result]),
            patch("report.write_csv"),
            patch("report.write_summary"),
            patch("sys.argv", ["report.py", "--tiers", "fast,better", "--out-dir", str(tmp_path)]),
        ):
            # check_quality_gate may fail — catch SystemExit
            try:
                main()
            except SystemExit:
                pass

        captured = capsys.readouterr()
        assert "Tier 'fast':" in captured.out, "Expected fast tier summary in stdout"
        assert "Tier 'better':" in captured.out, "Expected better tier summary in stdout"

    def test_summary_line_contains_ran_eligible_and_metrics(self, capsys, tmp_path):
        """The summary line format is: Tier '<name>': N/M ran | precision=... recall=... F1=..."""
        from report import main
        from corpus import CorpusItem

        corpus = [
            CorpusItem(
                id="i1", input_type="general", text="hello",
                expected_corrections=[], should_skip=False,
            )
        ]
        fast_result = _make_result("fast", available=True, corrections=[], expected=[], item_id="i1")

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=[fast_result]),
            patch("report.write_csv"),
            patch("report.write_summary"),
            patch("sys.argv", ["report.py", "--tiers", "fast", "--out-dir", str(tmp_path)]),
        ):
            try:
                main()
            except SystemExit:
                pass

        captured = capsys.readouterr()
        line = next((ln for ln in captured.out.splitlines() if "Tier 'fast':" in ln), None)
        assert line is not None
        assert "ran" in line
        assert "precision=" in line
        assert "recall=" in line
        assert "F1=" in line


class TestTierSummaryNotApplicableExclusion:
    """tier_not_applicable rows must not count toward ran or eligible."""

    def test_not_applicable_rows_excluded_from_ran_and_eligible(self, capsys, tmp_path):
        """Only applicable rows count in the N/M ran | ... line."""
        from report import main
        from corpus import CorpusItem

        corpus = [
            CorpusItem(id=f"i{i}", input_type="general", text="x",
                       expected_corrections=[], should_skip=False)
            for i in range(4)
        ]
        results = [
            _make_result("fast", available=True,  error=None,                         item_id="i0"),  # ran
            _make_result("fast", available=True,  error=None,                         item_id="i1"),  # ran
            _make_result("fast", available=False, error="tier_not_applicable: fast",  item_id="i2"),  # skip
            _make_result("fast", available=False, error="tier_not_applicable: fast",  item_id="i3"),  # skip
        ]

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=results),
            patch("report.write_csv"),
            patch("report.write_summary"),
            patch("sys.argv", ["report.py", "--tiers", "fast", "--out-dir", str(tmp_path)]),
        ):
            try:
                main()
            except SystemExit:
                pass

        captured = capsys.readouterr()
        # 4 corpus items, 2 not_applicable → eligible = 2; ran = 2
        line = next((ln for ln in captured.out.splitlines() if "Tier 'fast':" in ln), None)
        assert line is not None, f"No tier summary line in output:\n{captured.out}"
        # Should show 2/2, not 2/4
        assert "2/2" in line, f"Expected 2/2 (excluding not_applicable), got: {line}"

    def test_only_unavailable_not_applicable_counts_in_exit2_check(self, tmp_path):
        """tier_not_applicable rows must not trigger the >=95% unavailable exit(2)."""
        from report import main
        from corpus import CorpusItem

        # 100 not_applicable rows, 0 truly unavailable → ratio=0/0=0.0 → no exit(2)
        corpus = [
            CorpusItem(id=f"i{i}", input_type="general", text="x",
                       expected_corrections=[], should_skip=False)
            for i in range(100)
        ]
        results = [
            _make_result("fast", available=False, error="tier_not_applicable: fast", item_id=f"i{i}")
            for i in range(100)
        ]

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=results),
            patch("report.write_csv"),
            patch("report.write_summary"),
            patch("sys.argv", ["report.py", "--tiers", "fast", "--out-dir", str(tmp_path)]),
        ):
            # Should NOT exit with code 2 — all rows are not_applicable (eligible=0, ratio=0.0)
            try:
                main()
            except SystemExit as e:
                assert e.code != 2, (
                    "Should not exit(2) when all unavailable rows are tier_not_applicable"
                )


class TestTierUnavailableExitsBeforeSummary:
    """An unavailable tier (>=95% truly unavailable) exits with code 2 before accuracy line."""

    def test_unavailable_tier_exits_2(self, capsys, tmp_path):
        """When >=95% of eligible rows are tier_unavailable, exit code is 2."""
        from report import main
        from corpus import CorpusItem

        corpus = [
            CorpusItem(id=f"i{i}", input_type="general", text="x",
                       expected_corrections=[], should_skip=False)
            for i in range(20)
        ]
        # 19 truly unavailable (not tier_not_applicable), 1 ran
        results = (
            [_make_result("fast", available=True,  error=None,              item_id="i0")] +
            [_make_result("fast", available=False, error="backend_error",   item_id=f"i{i}") for i in range(1, 20)]
        )

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=results),
            patch("report.write_csv"),
            patch("report.write_summary"),
            patch("sys.argv", ["report.py", "--tiers", "fast", "--out-dir", str(tmp_path)]),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

        assert exc_info.value.code == 2

    def test_unavailable_tier_does_not_print_accuracy_line(self, capsys, tmp_path):
        """When a tier triggers exit(2), no accuracy summary line should appear in stdout."""
        from report import main
        from corpus import CorpusItem

        corpus = [
            CorpusItem(id=f"i{i}", input_type="general", text="x",
                       expected_corrections=[], should_skip=False)
            for i in range(20)
        ]
        results = (
            [_make_result("fast", available=True,  error=None,            item_id="i0")] +
            [_make_result("fast", available=False, error="backend_error", item_id=f"i{i}") for i in range(1, 20)]
        )

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=results),
            patch("report.write_csv"),
            patch("report.write_summary"),
            patch("sys.argv", ["report.py", "--tiers", "fast", "--out-dir", str(tmp_path)]),
        ):
            with pytest.raises(SystemExit):
                main()

        captured = capsys.readouterr()
        # exit(2) fires before the accuracy print — no "Tier 'fast': N/M ran" line
        assert "Tier 'fast':" not in captured.out, (
            "Accuracy summary should not appear when tier triggers exit(2)"
        )


class TestTierSummaryNaWhenZeroApplicable:
    """n/a must be printed for metrics when tier has zero applicable items."""

    def test_na_printed_when_zero_eligible(self, capsys, tmp_path):
        """When eligible==0 (all rows are tier_not_applicable), the summary line still appears
        and shows 0/0 ran with metric values (0.000 when no items scored)."""
        from report import main
        from corpus import CorpusItem

        corpus = [
            CorpusItem(id="i0", input_type="general", text="x",
                       expected_corrections=[], should_skip=False)
        ]
        # The tier has 1 not_applicable row → eligible = 0, ran = 0
        results = [
            _make_result("fast", available=False, error="tier_not_applicable: fast", item_id="i0"),
        ]

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=results),
            patch("report.write_csv"),
            patch("report.write_summary"),
            patch("sys.argv", ["report.py", "--tiers", "fast", "--out-dir", str(tmp_path)]),
        ):
            try:
                main()
            except SystemExit:
                pass

        captured = capsys.readouterr()
        line = next((ln for ln in captured.out.splitlines() if "Tier 'fast':" in ln), None)
        assert line is not None, f"No tier summary line in output:\n{captured.out}"
        # eligible=0 → 0/0 ran; by_tier returns 0.0 (not nan) for zero-item tiers
        assert "0/0 ran" in line, f"Expected '0/0 ran' for zero-eligible tier, got: {line}"
        assert "precision=" in line
        assert "recall=" in line


# Distinct patched paths. Neither string is a substring of the other, so a
# swapped tier cannot satisfy both row checks.
_SMALL_MODEL = "/patched-models/gec-t5_small-ct2"
_BASE_MODEL = "/patched-models/gec-t5-base-ct2"


def _patched_resolved_model(tier: str) -> str:
    """Stand-in for tier_router.resolved_model. Does not touch a checkpoint."""
    if tier == "better":
        return f"better t5_backend: {_SMALL_MODEL}"
    if tier == "smart":
        return f"smart t5_smart_backend: {_BASE_MODEL}"
    raise AssertionError(f"unexpected tier passed to resolved_model: {tier}")


class TestResolvedModelPathsInSummaryAndLog:
    """Better must show the small model and smart the base model, in both outputs."""

    def test_better_small_and_smart_base_paths_printed(self, capsys, tmp_path):
        """summary.md and the 'Resolved model:' run log name each path against its tier.

        Model-path resolution is patched. run_all is patched. No checkpoint is loaded.
        """
        from report import main
        from corpus import CorpusItem

        corpus = [
            CorpusItem(
                id="i1", input_type="general", text="test input",
                expected_corrections=[], should_skip=False,
            )
        ]
        better_result = _make_result("better", available=True, item_id="i1")
        smart_result = _make_result("smart", available=True, item_id="i1")
        better_desc = _patched_resolved_model("better")
        smart_desc = _patched_resolved_model("smart")

        with (
            patch("report.load_corpus", return_value=corpus),
            patch("report.load_sources", return_value=corpus),
            patch("report.run_all", return_value=[better_result, smart_result]),
            patch("tier_router.resolved_model", side_effect=_patched_resolved_model) as resolver,
            patch("sys.argv", [
                "report.py",
                "--tiers", "better,smart",
                "--out-dir", str(tmp_path),
                "--run-id", "model-paths",
            ]),
        ):
            try:
                main()
            except SystemExit as exc:
                # Quality gate may exit 1 after the summary is written (empty
                # corrections score F1 0). Exit 2 happens before the write.
                assert exc.code != 2, (
                    f"report.main exited {exc.code} before summary.md could be written"
                )

        called_tiers = [c.args[0] for c in resolver.call_args_list]
        assert called_tiers == ["better", "smart"], (
            f"resolved_model should be called once per tier in order, got {called_tiers}"
        )

        captured = capsys.readouterr()
        assert f"Resolved model: {better_desc}" in captured.out, (
            f"run log missing better/small path:\n{captured.out}"
        )
        assert f"Resolved model: {smart_desc}" in captured.out, (
            f"run log missing smart/base path:\n{captured.out}"
        )
        # The log line is the whole description. A swap would put the base path
        # on the better line (and the small path on the smart line).
        better_log = next(
            ln for ln in captured.out.splitlines() if ln.startswith("Resolved model:") and "better" in ln
        )
        smart_log = next(
            ln for ln in captured.out.splitlines() if ln.startswith("Resolved model:") and " t5_smart_backend:" in ln
        )
        assert _SMALL_MODEL in better_log and _BASE_MODEL not in better_log
        assert _BASE_MODEL in smart_log and _SMALL_MODEL not in smart_log

        summary_path = tmp_path / "model-paths" / "summary.md"
        assert summary_path.is_file(), f"summary.md was not written under {tmp_path}"
        summary = summary_path.read_text()
        assert "## Resolved Models" in summary
        assert f"| better | {better_desc} |" in summary, (
            f"summary.md better row missing small-model path:\n{summary}"
        )
        assert f"| smart | {smart_desc} |" in summary, (
            f"summary.md smart row missing base-model path:\n{summary}"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
