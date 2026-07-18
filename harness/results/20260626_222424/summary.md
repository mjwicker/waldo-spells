# Test Harness Results — 20260626_222424

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=166.67, p95=6509.45, p99=33156.49, mean=1905.11
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.538 | 0.538 | 0.538 | 0.600 | 0.000 | 32 | 144.13 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 4.37 |
| smart | 0.667 | 0.615 | 0.640 | 0.500 | 0.000 | 32 | 3295.27 |

## Semantic Match Score (MiniLM cosine similarity)

_MiniLM model not available — run `python scripts/export_cola_onnx.py` or check models/all-MiniLM-L6-v2-onnx/_

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.545 | 0.333 | 0.414 | 0.455 | 24 | 182.86 |
| email | 0.667 | 0.500 | 0.571 | 0.429 | 24 | 224.17 |
| github | 0.615 | 0.533 | 0.571 | 0.417 | 24 | 149.82 |
| slack | 0.611 | 0.500 | 0.550 | 0.700 | 24 | 166.73 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.617 | 0.468 | 0.532 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
