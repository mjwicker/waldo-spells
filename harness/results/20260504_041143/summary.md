# Test Harness Results — 20260504_041143

## Overall Metrics

- Total runs: 1296
- Latency (ms): p50=1.65, p95=2.69, p99=4.66, mean=1.80
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 432 | 0.00 |
| fast | 0.155 | 0.022 | 0.039 | 0.221 | 0.000 | 432 | 1.65 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 432 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 24 | 1.68 |
| email | 0.750 | 0.125 | 0.214 | 0.100 | 24 | 1.89 |
| general | 0.000 | 0.000 | 0.000 | 0.075 | 1200 | 1.65 |
| github | 0.600 | 0.200 | 0.300 | 0.200 | 24 | 2.15 |
| slack | 1.000 | 0.136 | 0.240 | 0.000 | 24 | 1.71 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.000 | 0.000 | 0.000 | 0.000 | 75 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 114 |
| Preposition | 0.000 | 0.000 | 0.000 | 0.000 | 78 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 99 |
| Subject-Verb Agreement | 0.000 | 0.000 | 0.000 | 0.000 | 84 |
| Verb Tense | 0.000 | 0.000 | 0.000 | 0.000 | 72 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 78 |
| unknown | 0.750 | 0.114 | 0.198 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 600
