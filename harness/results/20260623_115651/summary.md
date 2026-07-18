# Test Harness Results — 20260623_115651

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=78.90, p95=3503.53, p99=9584.34, mean=963.97
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.407 | 0.423 | 0.415 | 0.696 | 0.000 | 32 | 67.18 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 2.36 |
| smart | 0.538 | 0.538 | 0.538 | 0.667 | 0.000 | 32 | 2050.97 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.300 | 0.167 | 0.214 | 0.583 | 24 | 81.64 |
| email | 0.550 | 0.458 | 0.500 | 0.600 | 24 | 88.06 |
| github | 0.462 | 0.400 | 0.429 | 0.500 | 24 | 67.00 |
| slack | 0.600 | 0.545 | 0.571 | 0.727 | 24 | 78.90 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.508 | 0.405 | 0.451 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
