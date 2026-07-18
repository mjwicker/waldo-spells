# Test Harness Results — 20260624_163238

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=178.34, p95=26167.77, p99=104139.47, mean=8094.24
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.407 | 0.423 | 0.415 | 0.696 | 0.000 | 32 | 137.69 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 6.52 |
| smart | 0.583 | 0.538 | 0.560 | 0.588 | 0.000 | 32 | 17971.49 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.333 | 0.167 | 0.222 | 0.500 | 24 | 193.27 |
| email | 0.526 | 0.417 | 0.465 | 0.600 | 24 | 309.03 |
| github | 0.462 | 0.400 | 0.429 | 0.500 | 24 | 136.91 |
| slack | 0.650 | 0.591 | 0.619 | 0.700 | 24 | 178.34 |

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
