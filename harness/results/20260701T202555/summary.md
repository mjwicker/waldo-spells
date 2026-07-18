# Test Harness Results — 20260701T202555

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| edge | 0 | 4838 |

## Overall Metrics

- Total runs: 0
- Latency (ms): p50=0.00, p95=0.00, p99=0.00, mean=0.00
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| edge | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 4838 | 0.00 |

## Semantic Match Score (MiniLM cosine similarity)

_MiniLM model not available — run `python scripts/export_cola_onnx.py` or check models/all-MiniLM-L6-v2-onnx/_

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |
| email | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |
| general | 0.000 | 0.000 | 0.000 | 0.000 | 4806 | 0.00 |
| github | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |
| slack | 0.000 | 0.000 | 0.000 | 0.000 | 8 | 0.00 |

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
| unknown | 0.000 | 0.000 | 0.000 | 0.000 | 88 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 3000
