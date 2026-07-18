# Test Harness Results — 20260625_164114

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=775.71, p95=46906.80, p99=144258.50, mean=13469.88
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.538 | 0.538 | 0.538 | 0.600 | 0.000 | 32 | 389.39 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 21.89 |
| smart | 0.680 | 0.654 | 0.667 | 0.500 | 0.000 | 32 | 24255.71 |

## Semantic Match Score (MiniLM cosine similarity)

_MiniLM model not available — run `python scripts/export_cola_onnx.py` or check models/all-MiniLM-L6-v2-onnx/_

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.545 | 0.333 | 0.414 | 0.455 | 24 | 615.99 |
| email | 0.667 | 0.500 | 0.571 | 0.429 | 24 | 1414.81 |
| github | 0.615 | 0.533 | 0.571 | 0.417 | 24 | 779.73 |
| slack | 0.632 | 0.545 | 0.585 | 0.700 | 24 | 441.28 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.623 | 0.481 | 0.543 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
