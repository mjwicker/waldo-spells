# Test Harness Results — 20260502_084657

## Overall Metrics

- Total runs: 132
- Latency (ms): p50=0.85, p95=1.97, p99=2.96, mean=1.11
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| fast | 0.321 | 0.074 | 0.120 | 0.297 | 0.000 | 132 | 0.85 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.86 |
| email | 0.750 | 0.375 | 0.500 | 0.250 | 8 | 0.96 |
| general | 0.000 | 0.000 | 0.000 | 0.302 | 100 | 0.83 |
| github | 0.600 | 0.600 | 0.600 | 0.500 | 8 | 1.30 |
| slack | 1.000 | 0.375 | 0.545 | 0.000 | 8 | 0.90 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.000 | 0.000 | 0.000 | 0.000 | 7 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 9 |
| Preposition | 0.000 | 0.000 | 0.000 | 0.000 | 5 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 10 |
| Subject-Verb Agreement | 0.000 | 0.000 | 0.000 | 0.000 | 6 |
| Verb Tense | 0.000 | 0.000 | 0.000 | 0.000 | 5 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 8 |
| unknown | 0.750 | 0.333 | 0.462 | 0.000 | 32 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 50
