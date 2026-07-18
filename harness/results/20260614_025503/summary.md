# Test Harness Results — 20260614_025503

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 1088 | 0 |
| fast | 588 | 500 |
| smart | 0 | 1088 |

## Overall Metrics

- Total runs: 1676
- Latency (ms): p50=76.91, p95=301.25, p99=489.46, mean=95.60
- String match rate: 0.235
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.685 | 0.699 | 0.692 | 0.455 | 0.242 | 1088 | 112.13 |
| fast | 0.106 | 0.170 | 0.131 | 0.251 | 0.000 | 588 | 3.00 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1088 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.200 | 0.056 | 0.087 | 0.400 | 24 | 93.64 |
| email | 0.583 | 0.292 | 0.389 | 0.385 | 24 | 111.77 |
| general | 0.602 | 0.239 | 0.342 | 0.242 | 3168 | 77.00 |
| github | 0.444 | 0.267 | 0.333 | 0.417 | 24 | 131.97 |
| slack | 0.615 | 0.364 | 0.457 | 0.625 | 24 | 74.06 |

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
