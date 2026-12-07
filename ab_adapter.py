"""A/B adapter for WaldoSpells (T-AB-ADAPTER-SPELLS-1).

Implements the contract in Wiki/scripts/ab/README.md (T-AB-CORE-1) so the shared
launcher (Wiki/scripts/ab/ab_run.py) can race two harness tiers over the same
corpus items. The adapter REPORTS ONLY: it writes nothing and changes no config.

Arms. An arm spec is a JSON object naming one harness tier, for example
{"tier": "smart"} or {"tier": "better"} (the first smoke comparison, locked by
Michael 2026-10-20). An optional "name" labels the arm in the report. Any key in
harness.runner.TIER_BACKENDS is accepted, so the same adapter can race fast,
edge or harper later. The arm is mapped onto the harness pipeline by calling
harness.runner.run_one(item, tier), the same path the quality gate scores.

Unit. One corpus item (harness/corpus.jsonl, items with should_skip false). Both
arms receive the identical item list from load_data, in the same order. Records
pair across arms by the item id.

Primary metric. f1, FIRST in SPEC["metrics"], locked by Michael (2026-10-14 rule,
2026-10-20 decision). The other metrics are retained. f1 here is the quality
gate's own number: summarize pools true/false positives and false negatives
across items (counted by harness.metrics.true_positives and friends) and applies
the same formula as harness.metrics.f1, so a tier's adapter f1 equals its gate f1.

Unavailable tiers. A tier whose backend is not available on this machine (no
model file, no binary) scores nothing. Its records carry available=false and no
numeric metric fields, and summarize reports items_scored=0. If a tier is
unavailable for EVERY item, run_arm raises: a comparison against an arm that never
ran is not a comparison, and a silent f1 of 0.0 would read as a real result.

Determinism. The adapter adds no randomness; `seed` is accepted and unused. A
model tier may itself be non-deterministic, in which case a rerun can differ.

Import rule. The launcher imports this module in its own process; project modules
(harness.runner pulls in the wrapper backends) are imported lazily inside
functions so module scope stays stdlib only.
"""

from __future__ import annotations

import json
import logging
import os
import statistics
import sys
from pathlib import Path
from typing import Any, Iterator

logger = logging.getLogger("waldospells.ab_adapter")

_REPO = Path(__file__).resolve().parent
_HARNESS = _REPO / "harness"

SPLIT_NAME = "builtin-corpus"
CORPUS_PATH = _HARNESS / "corpus.jsonl"
# Optional cap on items, for smoke runs. Applied in load_data, so both arms see
# the same slice. Unset means the whole corpus.
LIMIT_ENV = "WALDOSPELLS_AB_LIMIT"

# f1 FIRST: the launcher compares the first entry and has no override.
SPEC: dict[str, Any] = {
    "project": "waldospells",
    "metrics": ["f1", "precision", "recall", "fp_rate", "latency_mean_ms"],
    "unit": "one corpus item run through one tier",
    "split": SPLIT_NAME,
}

_ARM_KEYS = {"name", "tier"}


def _runner_modules() -> tuple[Any, Any]:
    """Import harness.runner and harness.metrics the way the harness tests do."""
    if str(_HARNESS) not in sys.path:
        sys.path.insert(0, str(_HARNESS))
    if str(_REPO) not in sys.path:
        sys.path.insert(0, str(_REPO))
    import metrics  # type: ignore[import-not-found]
    import runner  # type: ignore[import-not-found]

    return runner, metrics


def resolve_arm(arm: dict[str, Any]) -> str:
    """Return the tier name for an arm spec, or raise ValueError."""
    unknown = set(arm) - _ARM_KEYS
    if unknown:
        raise ValueError(f"unknown arm spec keys: {sorted(unknown)}")
    tier = arm.get("tier")
    if not isinstance(tier, str) or not tier:
        raise ValueError('arm spec needs a "tier", e.g. {"tier": "smart"}')
    runner, _ = _runner_modules()
    if tier not in runner.TIER_BACKENDS:
        raise ValueError(f"unknown tier {tier!r}; choose from {sorted(runner.TIER_BACKENDS)}")
    return tier


def load_data(split: str, corpus_path: Path | None = None) -> dict[str, Any]:
    """Launcher hook: the corpus items to score, JSON-serializable. No network."""
    if split != SPLIT_NAME:
        raise ValueError(f"unknown split {split!r}; this adapter only supports {SPLIT_NAME!r}")
    path = corpus_path or CORPUS_PATH
    items: list[dict[str, Any]] = []
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("should_skip", False):
                continue
            items.append(row)
    if not items:
        raise ValueError(f"{path} has no scorable items")
    limit = os.environ.get(LIMIT_ENV)
    if limit:
        items = items[: int(limit)]
    return {"split": split, "corpus": str(path), "items": items}


def _run_one(item_dict: dict[str, Any], tier: str) -> Any:
    """Run one corpus item through one tier via the harness runner."""
    runner, _ = _runner_modules()
    from corpus import CorpusItem  # type: ignore[import-not-found]

    return runner.run_one(CorpusItem.from_dict(item_dict), tier)


def _record(item_id: str, arm_name: str, tier: str, result: Any) -> dict[str, Any]:
    _, metrics = _runner_modules()
    record: dict[str, Any] = {"unit": item_id, "arm": arm_name, "tier": tier}
    record["available"] = bool(result.available)
    if not result.available:
        record["error"] = result.error
        return record
    tp = metrics.true_positives(result)
    fp = metrics.false_positives(result)
    fn = metrics.false_negatives(result)
    tn = metrics.true_negatives(result)
    # Per-item numbers use the gate's formulas on a single item; an item with no
    # labeled errors and no corrections has precision/recall/f1 of 0.0 by that
    # definition, so the pooled values in summarize are the ones to read.
    record.update(
        {
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "f1": metrics.f1([result]),
            "precision": metrics.precision([result]),
            "recall": metrics.recall([result]),
            "fp_rate": metrics.fp_rate([result]),
            "latency_mean_ms": float(result.latency_ms),
            "error": result.error,
            "corrections": len(result.corrections),
        }
    )
    return record


def run_arm(arm: dict[str, Any], seed: int, data: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Yield one record per corpus item: its counts and metrics under this tier.

    `seed` is unused; see the module docstring.
    """
    tier = resolve_arm(arm)
    arm_name = str(arm.get("name", tier))
    items = data["items"]
    if not items:
        raise ValueError("data has no corpus items")
    unavailable = 0
    for item in items:
        record = _record(str(item["id"]), arm_name, tier, _run_one(item, tier))
        if not record["available"]:
            unavailable += 1
        yield record
    logger.info("arm %s tier=%s items=%d unavailable=%d", arm_name, tier, len(items), unavailable)
    if unavailable == len(items):
        raise RuntimeError(
            f"tier {tier!r} was unavailable for all {len(items)} items "
            "(missing model or binary); nothing to compare"
        )


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Pool one arm's records into the gate's numbers.

    precision, recall and f1 come from pooled tp/fp/fn counts (micro average),
    matching harness.metrics. fp_rate is fp / (fp + tn) pooled. latency is the mean
    over scored items. Extras: items_scored and items_unavailable.
    """
    scored = [r for r in records if r.get("available") and "tp" in r]
    out: dict[str, Any] = {
        "f1": 0.0, "precision": 0.0, "recall": 0.0, "fp_rate": 0.0, "latency_mean_ms": 0.0,
        "items_scored": len(scored),
        "items_unavailable": sum(1 for r in records if not r.get("available", True)),
    }
    if not scored:
        return out
    tp = sum(r["tp"] for r in scored)
    fp = sum(r["fp"] for r in scored)
    fn = sum(r["fn"] for r in scored)
    tn = sum(r["tn"] for r in scored)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    out["precision"] = prec
    out["recall"] = rec
    out["f1"] = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    out["fp_rate"] = fp / (fp + tn) if (fp + tn) else 0.0
    out["latency_mean_ms"] = statistics.fmean(r["latency_mean_ms"] for r in scored)
    return out
