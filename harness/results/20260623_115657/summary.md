# Test Harness Results — 20260623_115657

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=170.99, p95=25603.24, p99=98653.46, mean=7915.95
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.407 | 0.423 | 0.415 | 0.696 | 0.000 | 32 | 144.44 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 4.15 |
| smart | 0.583 | 0.538 | 0.560 | 0.588 | 0.000 | 32 | 17915.82 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.333 | 0.167 | 0.222 | 0.500 | 24 | 152.45 |
| email | 0.526 | 0.417 | 0.465 | 0.600 | 24 | 256.85 |
| github | 0.462 | 0.400 | 0.429 | 0.500 | 24 | 148.40 |
| slack | 0.650 | 0.591 | 0.619 | 0.700 | 24 | 170.99 |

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
