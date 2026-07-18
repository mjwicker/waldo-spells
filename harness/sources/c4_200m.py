"""
Adapter stub: C4_200M -> CorpusItem (CC BY 4.0).

The bz2 files in data_sources/C4_200M*/ contain EDIT RECORDS only
(md5_hash, byte_start, byte_end, replacement). Producing sentence pairs
requires the full C4 corpus (downloaded separately via c4200m_get_target_sentences.py).

This adapter yields nothing until sentence_pairs TSV files are present in
data_sources/C4_200M*/sentence_pairs/. To generate them:
  1. Download C4 corpus (see README.md in data_sources/C4_200M*/)
  2. Run c4200m_get_target_sentences.py for each shard
  3. Run c4200m_make_sentence_pairs.py to produce tab-separated (source, target) TSVs
  4. Place output TSVs in data_sources/C4_200M*/sentence_pairs/*.tsv
"""

import bz2
import csv
from pathlib import Path

_C4_ROOT = Path(__file__).parent.parent.parent / "data_sources"
_PAIRS_GLOB = "C4_200M*/sentence_pairs/*.tsv"


def _iter_pairs():
    pairs_files = list(_C4_ROOT.glob(_PAIRS_GLOB))
    if not pairs_files:
        return
    for tsv_path in pairs_files:
        with open(tsv_path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if "\t" not in line:
                    continue
                source, target = line.split("\t", 1)
                if source.strip() and target.strip():
                    yield source.strip(), target.strip()


def load(sample: int, seed: int):
    """Yield CorpusItems from C4_200M sentence pairs (if available)."""
    from corpus import CorpusItem
    from .base import reservoir_sample
    from .align import diff_to_spans

    pairs_files = list(_C4_ROOT.glob(_PAIRS_GLOB))
    if not pairs_files:
        print(
            "[c4_200m] No sentence_pairs TSV files found — "
            "run c4200m_make_sentence_pairs.py first (see sources/c4_200m.py docstring)"
        )
        return

    rows = reservoir_sample(_iter_pairs(), sample, seed)

    for i, (source, target) in enumerate(rows):
        spans = diff_to_spans(source, target)
        if len(spans) > 5:
            continue  # Skip likely bad alignments

        yield CorpusItem(
            id=f"c4_{i:05d}",
            input_type="general",
            text=source,
            expected_corrections=spans,
            should_skip=False,
            task="span_correction",
            expected_label=None,
            error_type=None,
            source="c4_200m",
        )
