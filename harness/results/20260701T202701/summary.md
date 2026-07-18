# Test Harness Results — 20260701T202701

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| edge | 3000 | 1838 |

## Overall Metrics

- Total runs: 3000
- Latency (ms): p50=6.87, p95=13.65, p99=18.66, mean=7.68
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: 0.927

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| edge | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 3000 | 6.87 |

## Semantic Match Score (MiniLM cosine similarity)

| Tier | Mean sim | n scored | Gold ≥0.95 | Silver 0.80–0.95 | Bronze 0.60–0.80 | Miss <0.60 |
|------|----------|----------|------------|------------------|------------------|------------|
| edge | n/a | 0 | — | — | — | — |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |
| email | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |
| general | 0.000 | 0.000 | 0.000 | 0.000 | 4806 | 6.87 |
| github | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |
| slack | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.000 | 0.000 | 0.000 | 0.000 | 248 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 273 |
| Preposition | 0.000 | 0.000 | 0.000 | 0.000 | 238 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 249 |
| Subject-Verb Agreement | 0.000 | 0.000 | 0.000 | 0.000 | 277 |
| Verb Tense | 0.000 | 0.000 | 0.000 | 0.000 | 236 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 229 |
| unknown | 0.000 | 0.000 | 0.000 | 0.000 | 88 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: 0.927
- Tone-task runs: 3000
