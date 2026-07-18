# Test Harness Results — 20260624_163225

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=252.41, p95=44965.22, p99=59855.27, mean=11266.92
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.407 | 0.423 | 0.415 | 0.696 | 0.000 | 32 | 195.69 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 9.55 |
| smart | 0.583 | 0.538 | 0.560 | 0.625 | 0.000 | 32 | 30068.75 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.300 | 0.167 | 0.214 | 0.583 | 24 | 386.44 |
| email | 0.550 | 0.458 | 0.500 | 0.600 | 24 | 124.62 |
| github | 0.500 | 0.400 | 0.444 | 0.462 | 24 | 195.69 |
| slack | 0.632 | 0.545 | 0.585 | 0.700 | 24 | 275.74 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.525 | 0.405 | 0.457 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
