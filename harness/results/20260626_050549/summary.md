# Test Harness Results — 20260626_050549

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=189.06, p95=5369.16, p99=24282.25, mean=1530.28
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.538 | 0.538 | 0.538 | 0.600 | 0.000 | 32 | 167.25 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 2.54 |
| smart | 0.654 | 0.654 | 0.654 | 0.529 | 0.000 | 32 | 2884.04 |

## Semantic Match Score (MiniLM cosine similarity)

_MiniLM model not available — run `python scripts/export_cola_onnx.py` or check models/all-MiniLM-L6-v2-onnx/_

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.545 | 0.333 | 0.414 | 0.455 | 24 | 175.07 |
| email | 0.632 | 0.500 | 0.558 | 0.467 | 24 | 256.62 |
| github | 0.615 | 0.533 | 0.571 | 0.417 | 24 | 176.55 |
| slack | 0.632 | 0.545 | 0.585 | 0.700 | 24 | 187.90 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.613 | 0.481 | 0.539 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
