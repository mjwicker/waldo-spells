# Test Harness Results — 20260525T093859

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| fast | 3032 | 1750 |

## Overall Metrics

- Total runs: 4782
- Latency (ms): p50=1.07, p95=2.50, p99=3.68, mean=1.28
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| fast | 0.012 | 0.333 | 0.023 | 0.233 | 0.000 | 3032 | 1.07 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.98 |
| email | 0.750 | 0.375 | 0.500 | 0.250 | 8 | 1.08 |
| general | 0.000 | 0.000 | 0.000 | 0.232 | 4750 | 1.07 |
| github | 0.600 | 0.600 | 0.600 | 0.500 | 8 | 1.47 |
| slack | 1.000 | 0.375 | 0.545 | 0.000 | 8 | 0.99 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| Article | 0.000 | 0.000 | 0.000 | 0.000 | 248 |
| Noun Form | 0.000 | 0.000 | 0.000 | 0.000 | 273 |
| Preposition | 0.000 | 0.000 | 0.000 | 0.000 | 238 |
| Pronoun | 0.000 | 0.000 | 0.000 | 0.000 | 249 |
| Subject-Verb Agreement | 0.000 | 0.000 | 0.000 | 0.000 | 277 |
| Verb Tense | 0.000 | 0.000 | 0.000 | 0.000 | 236 |
| Word Order | 0.000 | 0.000 | 0.000 | 0.000 | 229 |
| unknown | 0.750 | 0.333 | 0.462 | 0.000 | 32 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 3000
