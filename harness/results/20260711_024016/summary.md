# Test Harness Results — 20260711_024016

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=0.18, p95=3.56, p99=2237.63, mean=29.36
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 32 | 0.02 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 2.55 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 32 | 0.23 |

## Semantic Match Score (MiniLM cosine similarity)

| Tier | Mean sim | n scored | Gold ≥0.95 | Silver 0.80–0.95 | Bronze 0.60–0.80 | Miss <0.60 |
|------|----------|----------|------------|------------------|------------------|------------|
| better | n/a | 0 | — | — | — | — |
| fast | n/a | 0 | — | — | — | — |
| smart | n/a | 0 | — | — | — | — |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 24 | 0.18 |
| email | 0.500 | 0.042 | 0.077 | 0.100 | 24 | 0.18 |
| github | 0.600 | 0.200 | 0.300 | 0.200 | 24 | 0.27 |
| slack | 1.000 | 0.136 | 0.240 | 0.000 | 24 | 0.19 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.700 | 0.089 | 0.157 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
