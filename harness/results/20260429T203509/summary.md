# Test Harness Results — 20260429T203509

## Overall Metrics

- Total runs: 64
- Latency (ms): p50=912.06, p95=7864.33, p99=12138.67, mean=2200.44
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.458 | 0.423 | 0.440 | 0.650 | 0.000 | 32 | 68.32 |
| smart | 0.727 | 0.615 | 0.667 | 0.429 | 0.000 | 32 | 4357.07 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.444 | 0.333 | 0.381 | 0.556 | 16 | 1033.99 |
| email | 0.667 | 0.750 | 0.706 | 0.600 | 16 | 989.33 |
| github | 0.667 | 0.400 | 0.500 | 0.286 | 16 | 912.06 |
| slack | 0.538 | 0.500 | 0.519 | 0.750 | 16 | 945.89 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.587 | 0.519 | 0.551 | 0.000 | 64 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
