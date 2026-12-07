"""Rerank Hunspell suggestions by sentence context — non-generative bigram LM scorer.
v0.1: word bigram with Laplace smoothing (pure Python stdlib, no external deps)."""

import math
import re
from collections import Counter, defaultdict

def tokenize(text: str) -> list[str]:
    return re.findall(r"\b[\w']+\b", text.lower())

def build_bigram_lm(sentences: list[str]):
    """Build a word bigram LM from a list of sentences."""
    bigrams: dict[str, Counter] = defaultdict(Counter)
    unigrams = Counter()
    for sent in sentences:
        tokens = ["<s>"] + tokenize(sent) + ["</s>"]
        for w in tokens:
            unigrams[w] += 1
        for a, b in zip(tokens, tokens[1:]):
            bigrams[a][b] += 1
    vocab_size = len(unigrams)
    def log_prob(a: str, b: str) -> float:
        return math.log((bigrams[a].get(b, 0) + 1) / (unigrams.get(a, 0) + vocab_size))
    return log_prob, unigrams

def score_candidates(sentence: str, misspelled_token: str, candidates: list[str],
                     bigram_log_prob) -> list[tuple[str, float]]:
    """Score each candidate by substituting it into the sentence and computing avg bigram log-prob."""
    tokens = tokenize(sentence)
    misspelled_lower = misspelled_token.lower()
    results = []
    for cand in candidates:
        new_tokens = []
        for t in tokens:
            if t == misspelled_lower:
                new_tokens.append(cand.lower())
            else:
                new_tokens.append(t)
        sent_tokens = ["<s>"] + new_tokens + ["</s>"]
        logp = 0.0
        for a, b in zip(sent_tokens, sent_tokens[1:]):
            logp += bigram_log_prob(a, b)
        avg_logp = logp / max(len(sent_tokens), 1)
        results.append((cand, avg_logp))
    results.sort(key=lambda x: x[1], reverse=True)
    return results
