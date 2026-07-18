# Test Harness Results — 20260518_040609

## Overall Metrics

- Total runs: 3096
- Latency (ms): p50=1.67, p95=2.57, p99=3.76, mean=1.82
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1032 | 0.00 |
| fast | 0.062 | 0.010 | 0.017 | 0.252 | 0.000 | 1032 | 1.67 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1032 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 24 | 1.71 |
| email | 0.750 | 0.125 | 0.214 | 0.100 | 24 | 1.97 |
| general | 0.000 | 0.000 | 0.000 | 0.087 | 3000 | 1.67 |
| github | 0.600 | 0.200 | 0.300 | 0.200 | 24 | 2.20 |
| slack | 1.000 | 0.136 | 0.240 | 0.000 | 24 | 1.74 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.000 | 0.000 | 0.000 | 0.000 | 246 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 225 |
| Preposition | 0.000 | 0.000 | 0.000 | 0.000 | 231 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 210 |
| Subject-Verb Agreement | 0.000 | 0.000 | 0.000 | 0.000 | 207 |
| Verb Tense | 0.000 | 0.000 | 0.000 | 0.000 | 210 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 171 |
| unknown | 0.750 | 0.114 | 0.198 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 1500
