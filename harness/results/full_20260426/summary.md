# Test Harness Results — full_20260426

## Overall Metrics

- Total runs: 14346
- Latency (ms): p50=0.84, p95=1.77, p99=2.79, mean=0.96
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 4782 | 0.00 |
| fast | 0.012 | 0.003 | 0.005 | 0.233 | 0.000 | 4782 | 0.84 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 4782 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 24 | 0.85 |
| email | 0.750 | 0.125 | 0.214 | 0.100 | 24 | 0.93 |
| general | 0.000 | 0.000 | 0.000 | 0.081 | 14250 | 0.84 |
| github | 0.600 | 0.200 | 0.300 | 0.200 | 24 | 1.26 |
| slack | 1.000 | 0.136 | 0.240 | 0.000 | 24 | 0.90 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.000 | 0.000 | 0.000 | 0.000 | 744 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 819 |
| Preposition | 0.000 | 0.000 | 0.000 | 0.000 | 714 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 747 |
| Subject-Verb Agreement | 0.000 | 0.000 | 0.000 | 0.000 | 831 |
| Verb Tense | 0.000 | 0.000 | 0.000 | 0.000 | 708 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 687 |
| unknown | 0.750 | 0.114 | 0.198 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 9000
