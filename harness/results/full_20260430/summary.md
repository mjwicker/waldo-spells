# Test Harness Results — full_20260430

## Overall Metrics

- Total runs: 14346
- Latency (ms): p50=49.71, p95=3215.98, p99=5303.32, mean=806.06
- String match rate: 0.442
- Context detection accuracy: n/a
- Tone accuracy: 1.000

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.457 | 0.338 | 0.388 | 0.365 | 0.481 | 4782 | 49.71 |
| fast | 0.012 | 0.003 | 0.005 | 0.233 | 0.000 | 4782 | 1.85 |
| smart | 0.241 | 0.189 | 0.211 | 0.530 | 0.377 | 4782 | 2174.67 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.600 | 0.333 | 0.429 | 0.400 | 24 | 59.91 |
| email | 0.684 | 0.542 | 0.605 | 0.429 | 24 | 67.92 |
| general | 0.295 | 0.169 | 0.215 | 0.377 | 14250 | 49.60 |
| github | 0.636 | 0.467 | 0.538 | 0.364 | 24 | 70.68 |
| slack | 0.684 | 0.591 | 0.634 | 0.667 | 24 | 63.07 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.695 | 0.333 | 0.450 | 1.000 | 744 |
| Noun Form | 1.000 | 0.070 | 0.130 | 1.000 | 819 |
| Preposition | 1.000 | 0.303 | 0.465 | 1.000 | 714 |
| Pronoun | 1.000 | 0.080 | 0.149 | 0.000 | 747 |
| Subject-Verb Agreement | 1.000 | 0.467 | 0.637 | 0.000 | 831 |
| Verb Tense | 1.000 | 0.257 | 0.409 | 0.000 | 708 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 687 |
| unknown | 0.661 | 0.494 | 0.565 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: 1.000
- Tone-task runs: 9000
