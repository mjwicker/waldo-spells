"""Adapter: UCI sentiment labelled sentences -> CorpusItem (CC BY 4.0)."""

from pathlib import Path
from typing import Iterator

_SENTIMENT_DIR = (
    Path(__file__).parent.parent.parent
    / "data_sources"
    / "sentiment+labelled+sentences"
    / "sentiment labelled sentences"
)

_FILES = [
    "amazon_cells_labelled.txt",
    "imdb_labelled.txt",
    "yelp_labelled.txt",
]

_LABEL_MAP = {"0": "negative", "1": "positive"}


def _iter_lines() -> Iterator[tuple]:
    for filename in _FILES:
        path = _SENTIMENT_DIR / filename
        if not path.exists():
            print(f"[uci_sentiment] File not found: {path} — skipping")
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if "\t" not in line:
                    continue
                text, label = line.rsplit("\t", 1)
                text = text.strip()
                label = label.strip()
                if text and label in _LABEL_MAP:
                    yield text, _LABEL_MAP[label]


def load(sample: int, seed: int):
    """Yield CorpusItems from the UCI sentiment files."""
    from corpus import CorpusItem
    from .base import reservoir_sample

    rows = reservoir_sample(_iter_lines(), sample, seed)

    for i, (text, label) in enumerate(rows):
        yield CorpusItem(
            id=f"uci_{i:05d}",
            input_type="general",
            text=text,
            expected_corrections=[],
            should_skip=False,
            task="tone",
            expected_label=label,
            error_type=None,
            source="uci_sentiment",
        )
