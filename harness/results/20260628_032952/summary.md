# Test Harness Results — 20260628_032952

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=166.17, p95=36003.67, p99=71211.97, mean=8935.54
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.538 | 0.538 | 0.538 | 0.600 | 0.000 | 32 | 147.95 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 2.89 |
| smart | 0.625 | 0.385 | 0.476 | 0.429 | 0.000 | 32 | 17145.81 |

## Semantic Match Score (MiniLM cosine similarity)

_MiniLM model not available — run `python scripts/export_cola_onnx.py` or check models/all-MiniLM-L6-v2-onnx/_

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.500 | 0.222 | 0.308 | 0.400 | 24 | 149.57 |
| email | 0.692 | 0.375 | 0.486 | 0.333 | 24 | 190.36 |
| github | 0.538 | 0.467 | 0.500 | 0.462 | 24 | 165.67 |
| slack | 0.611 | 0.500 | 0.550 | 0.700 | 24 | 168.02 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.596 | 0.392 | 0.473 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
