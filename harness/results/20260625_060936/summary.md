# Test Harness Results — 20260625_060936

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=181.43, p95=27320.89, p99=130685.95, mean=9043.18
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.407 | 0.423 | 0.415 | 0.696 | 0.000 | 32 | 138.62 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 5.53 |
| smart | 0.565 | 0.500 | 0.531 | 0.625 | 0.000 | 32 | 19982.36 |

## Semantic Match Score (MiniLM cosine similarity)

_MiniLM model not available — run `python scripts/export_cola_onnx.py` or check models/all-MiniLM-L6-v2-onnx/_

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.300 | 0.167 | 0.214 | 0.583 | 24 | 363.17 |
| email | 0.526 | 0.417 | 0.465 | 0.600 | 24 | 274.86 |
| github | 0.500 | 0.400 | 0.444 | 0.462 | 24 | 138.62 |
| slack | 0.632 | 0.545 | 0.585 | 0.700 | 24 | 202.84 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.517 | 0.392 | 0.446 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
