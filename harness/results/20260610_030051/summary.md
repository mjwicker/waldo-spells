# Test Harness Results — 20260610_030051

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 1032 | 0 |
| fast | 532 | 500 |
| smart | 0 | 1032 |

## Overall Metrics

- Total runs: 3096
- Latency (ms): p50=59.04, p95=193.63, p99=299.93, mean=63.11
- String match rate: 0.500
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.567 | 0.361 | 0.441 | 0.411 | 0.515 | 1032 | 67.56 |
| fast | 0.062 | 0.333 | 0.105 | 0.252 | 0.000 | 532 | 2.86 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1032 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.250 | 0.056 | 0.091 | 0.333 | 24 | 70.83 |
| email | 0.636 | 0.292 | 0.400 | 0.333 | 24 | 83.25 |
| general | 0.456 | 0.113 | 0.181 | 0.225 | 3000 | 59.04 |
| github | 0.500 | 0.267 | 0.348 | 0.364 | 24 | 69.73 |
| slack | 0.615 | 0.364 | 0.457 | 0.625 | 24 | 36.91 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 1.000 | 0.333 | 0.500 | 1.000 | 246 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 225 |
| Preposition | 1.000 | 0.200 | 0.333 | 1.000 | 231 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 210 |
| Subject-Verb Agreement | 1.000 | 0.333 | 0.500 | 0.000 | 207 |
| Verb Tense | 1.000 | 0.167 | 0.286 | 0.000 | 210 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 171 |
| unknown | 0.556 | 0.253 | 0.348 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 1500
