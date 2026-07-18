"""Source adapter registry. Maps source name -> load(sample, seed) callable."""

from . import kaggle_gec, uci_sentiment, c4_200m

REGISTRY = {
    "kaggle_gec": kaggle_gec.load,
    "uci_sentiment": uci_sentiment.load,
    "c4_200m": c4_200m.load,
}
