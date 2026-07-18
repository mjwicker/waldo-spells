# Test Harness Results — 20260618_032633

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 0 | 32 |

## Overall Metrics

- Total runs: 48
- Latency (ms): p50=44.54, p95=71.70, p99=1240.91, mean=60.26
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.407 | 0.423 | 0.415 | 0.696 | 0.000 | 32 | 51.61 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 2.40 |
| smart | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 32 | 0.00 |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.200 | 0.056 | 0.087 | 0.400 | 24 | 44.55 |
| email | 0.545 | 0.250 | 0.343 | 0.385 | 24 | 48.04 |
| github | 0.444 | 0.267 | 0.333 | 0.417 | 24 | 40.76 |
| slack | 0.583 | 0.318 | 0.412 | 0.625 | 24 | 43.66 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.486 | 0.228 | 0.310 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
