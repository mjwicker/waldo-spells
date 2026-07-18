# Test Harness Results — 20260618_032441

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 0 | 32 |

## Overall Metrics

- Total runs: 48
- Latency (ms): p50=133.75, p95=257.60, p99=1349.08, mean=139.82
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.407 | 0.423 | 0.415 | 0.696 | 0.000 | 32 | 175.85 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 3.31 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 32 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.200 | 0.056 | 0.087 | 0.400 | 24 | 184.12 |
| email | 0.500 | 0.208 | 0.294 | 0.385 | 24 | 167.93 |
| github | 0.444 | 0.267 | 0.333 | 0.417 | 24 | 119.19 |
| slack | 0.615 | 0.364 | 0.457 | 0.625 | 24 | 108.13 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.486 | 0.228 | 0.310 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
