"""Per-generator comparison harness for T-SPELLS-CANDGEN-1.

Runs harness/rerank_test.jsonl through two candidate sources — Hunspell
alone vs. Hunspell + the phonetic generator (wrapper/candgen.py) — and
reports top-5 hit-rate for each, plus rerank_scorer top-1 accuracy on the
combined candidate list using each item's sentence context.

No LLM/ML scorer is used anywhere in this comparison: the phonetic
generator is pure normalization + lookup + edit distance, and the context
layer is the existing bigram LM in rerank_scorer.py.

Usage: uv run python3 harness/candgen_bench.py
"""

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT / "wrapper"))

import candgen  # noqa: E402 - needs sys.path.insert above first (sibling-dir module, not installed)
import enchant  # noqa: E402

from logging_utils import WaldoSpellsLogger  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from rerank_scorer import build_bigram_lm, score_candidates  # noqa: E402

logger = WaldoSpellsLogger("harness.candgen_bench")

CORPUS_PATH = Path(__file__).parent / "rerank_test.jsonl"


def load_corpus() -> list[dict]:
    with open(CORPUS_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def hunspell_only(token: str, d) -> list[str]:
    return d.suggest(token)[:5]


def hunspell_plus_candgen(token: str, d) -> list[str]:
    hunspell = d.suggest(token)[:5]
    phonetic = candgen.generate_candidates(token)
    if not phonetic:
        return list(dict.fromkeys(hunspell))[:5]
    # Hunspell first so its casing wins the case-insensitive dedup in
    # rank_candidates (matches wrapper/nuspell_backend.py's merge order).
    pool = list(dict.fromkeys(hunspell + phonetic))
    return candgen.rank_candidates(token, pool, limit=5, prefer_order=hunspell)


def top5_hit_rate(items: list[dict], suggest_fn, d) -> tuple:
    hits = 0
    misses = []
    for item in items:
        suggestions = suggest_fn(item["misspelled"], d)
        if item["correct"].lower() in [s.lower() for s in suggestions]:
            hits += 1
        else:
            misses.append(item["misspelled"])
    return hits, len(items), misses


def rerank_top1_rate(items: list[dict], d) -> tuple:
    """rerank_scorer top-1 accuracy on the Hunspell+candgen candidate pool,
    using each item's sentence as bigram context. Trains a tiny LM on the
    corpus's own sentences (harness-only; this is not the production path,
    which has no bigram model to train from at all)."""
    logp, _ = build_bigram_lm([it["sentence"] for it in items])
    hits = 0
    misses = []
    for item in items:
        candidates = hunspell_plus_candgen(item["misspelled"], d)
        if not candidates:
            misses.append(item["misspelled"])
            continue
        scored = score_candidates(item["sentence"], item["misspelled"], candidates, logp)
        top1 = scored[0][0] if scored else None
        if top1 and top1.lower() == item["correct"].lower():
            hits += 1
        else:
            misses.append(item["misspelled"])
    return hits, len(items), misses


def main() -> None:
    try:
        d = enchant.Dict("en_US")
    except Exception:
        logger.error("en_US Hunspell dictionary unavailable; cannot run comparison", exc_info=True)
        print("SKIP: en_US dictionary not available")
        return

    items = load_corpus()
    print(f"Corpus: {CORPUS_PATH.name} ({len(items)} items)\n")

    h_hits, total, h_misses = top5_hit_rate(items, hunspell_only, d)
    c_hits, _, c_misses = top5_hit_rate(items, hunspell_plus_candgen, d)
    r_hits, _, _r_misses = rerank_top1_rate(items, d)

    print("Per-generator comparison (top-5 hit rate):")
    print(f"  Hunspell-only:        {h_hits}/{total} ({100 * h_hits / total:.1f}%)")
    print(f"  Hunspell + candgen:   {c_hits}/{total} ({100 * c_hits / total:.1f}%)")
    print()
    print(f"rerank_scorer top-1 (on Hunspell+candgen pool): {r_hits}/{total} "
          f"({100 * r_hits / total:.1f}%)")
    print()

    rescued = sorted(set(h_misses) - set(c_misses))
    still_missing = sorted(set(c_misses))
    if rescued:
        print(f"Rescued by candgen ({len(rescued)}): {', '.join(rescued)}")
    if still_missing:
        print(f"Still missing from top-5 ({len(still_missing)}): {', '.join(still_missing)}")


if __name__ == "__main__":
    main()
