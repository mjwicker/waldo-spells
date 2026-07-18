# Test Harness Results — full_20260429

## Overall Metrics

- Total runs: 14346
- Latency (ms): p50=48.50, p95=2579.57, p99=3947.58, mean=675.04
- String match rate: 0.431
- Context detection accuracy: n/a
- Tone accuracy: 1.000

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.457 | 0.338 | 0.388 | 0.365 | 0.481 | 4782 | 48.50 |
| fast | 0.012 | 0.003 | 0.005 | 0.233 | 0.000 | 4782 | 1.83 |
| smart | 0.388 | 0.515 | 0.443 | 0.573 | 0.396 | 4782 | 1952.78 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.600 | 0.333 | 0.429 | 0.400 | 24 | 58.93 |
| email | 0.684 | 0.542 | 0.605 | 0.429 | 24 | 65.26 |
| general | 0.365 | 0.263 | 0.305 | 0.396 | 14250 | 48.41 |
| github | 0.636 | 0.467 | 0.538 | 0.364 | 24 | 65.13 |
| slack | 0.684 | 0.591 | 0.634 | 0.667 | 24 | 59.72 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.500 | 0.333 | 0.400 | 1.000 | 744 |
| Noun Form | 1.000 | 0.167 | 0.286 | 1.000 | 819 |
| Preposition | 1.000 | 0.500 | 0.667 | 1.000 | 714 |
| Pronoun | 1.000 | 0.200 | 0.333 | 0.000 | 747 |
| Subject-Verb Agreement | 1.000 | 0.667 | 0.800 | 0.000 | 831 |
| Verb Tense | 1.000 | 0.400 | 0.571 | 0.000 | 708 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 687 |
| unknown | 0.661 | 0.494 | 0.565 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: 1.000
- Tone-task runs: 9000
