# Test Harness Results — 20260614_181833

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 1088 | 0 |
| fast | 588 | 500 |
| smart | 0 | 1088 |

## Overall Metrics

- Total runs: 1676
- Latency (ms): p50=27.66, p95=91.89, p99=145.14, mean=30.22
- String match rate: 0.235
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.686 | 0.699 | 0.692 | 0.453 | 0.242 | 1088 | 31.56 |
| fast | 0.106 | 0.170 | 0.131 | 0.251 | 0.000 | 588 | 1.92 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1088 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.200 | 0.056 | 0.087 | 0.400 | 24 | 39.91 |
| email | 0.615 | 0.333 | 0.432 | 0.385 | 24 | 46.83 |
| general | 0.603 | 0.239 | 0.342 | 0.241 | 3168 | 27.67 |
| github | 0.444 | 0.267 | 0.333 | 0.417 | 24 | 40.17 |
| slack | 0.583 | 0.318 | 0.412 | 0.625 | 24 | 20.70 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 1.000 | 0.333 | 0.500 | 1.000 | 246 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 225 |
| Preposition | 1.000 | 0.333 | 0.500 | 0.000 | 231 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 210 |
| Subject-Verb Agreement | 1.000 | 0.333 | 0.500 | 0.000 | 207 |
| Verb Tense | 1.000 | 0.333 | 0.500 | 0.000 | 210 |
| Word Order | 1.000 | 0.333 | 0.500 | 0.333 | 171 |
| unknown | 0.767 | 0.246 | 0.373 | 0.058 | 264 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 1500
