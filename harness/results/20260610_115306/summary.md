# Test Harness Results — 20260610_115306

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 1032 | 0 |
| fast | 532 | 500 |
| smart | 0 | 1032 |

## Overall Metrics

- Total runs: 3096
- Latency (ms): p50=26.81, p95=90.81, p99=140.47, mean=29.81
- String match rate: 0.500
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.569 | 0.361 | 0.442 | 0.408 | 0.515 | 1032 | 30.03 |
| fast | 0.062 | 0.333 | 0.105 | 0.252 | 0.000 | 532 | 1.90 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1032 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.250 | 0.056 | 0.091 | 0.333 | 24 | 39.98 |
| email | 0.667 | 0.333 | 0.444 | 0.333 | 24 | 46.28 |
| general | 0.458 | 0.113 | 0.181 | 0.224 | 3000 | 26.82 |
| github | 0.500 | 0.267 | 0.348 | 0.364 | 24 | 39.60 |
| slack | 0.583 | 0.318 | 0.412 | 0.625 | 24 | 20.63 |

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
