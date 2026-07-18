# Test Harness Results — 20260711T204051

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| edge | 20 | 72 |
| fast | 56 | 36 |
| harper | 72 | 20 |

## Overall Metrics

- Total runs: 148
- Latency (ms): p50=18.70, p95=570.19, p99=583.55, mean=273.73
- String match rate: 0.057
- Context detection accuracy: n/a
- Tone accuracy: 1.000

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| edge | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 20 | 6.33 |
| fast | 0.714 | 0.286 | 0.408 | 0.129 | 0.000 | 56 | 1.88 |
| harper | 0.714 | 0.287 | 0.410 | 0.526 | 0.080 | 72 | 551.29 |

## Semantic Match Score (MiniLM cosine similarity)

| Tier | Mean sim | n scored | Gold ≥0.95 | Silver 0.80–0.95 | Bronze 0.60–0.80 | Miss <0.60 |
|------|----------|----------|------------|------------------|------------------|------------|
| edge | n/a | 0 | — | — | — | — |
| fast | n/a | 0 | — | — | — | — |
| harper | n/a | 0 | — | — | — | — |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.333 | 0.056 | 0.095 | 0.250 | 24 | 548.53 |
| email | 0.667 | 0.250 | 0.364 | 0.250 | 24 | 547.67 |
| general | 0.889 | 0.087 | 0.159 | 0.033 | 180 | 6.41 |
| github | 0.636 | 0.467 | 0.538 | 0.333 | 24 | 545.34 |
| slack | 0.625 | 0.227 | 0.333 | 0.500 | 24 | 549.04 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 1.000 | 0.333 | 0.500 | 1.000 | 6 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 3 |
| Preposition | 0.000 | 0.000 | 0.000 | 0.000 | 12 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 12 |
| Subject-Verb Agreement | 0.000 | 0.000 | 0.000 | 0.000 | 3 |
| Verb Tense | 1.000 | 0.167 | 0.286 | 0.000 | 15 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 9 |
| unknown | 0.683 | 0.178 | 0.283 | 0.000 | 156 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: 1.000
- Tone-task runs: 60
