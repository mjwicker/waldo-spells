# Test Harness Results — 20260704_132032

## Tier Availability

| Tier | Ran | Skipped (tier_unavailable) |
|------|-----|----------------------------|
| better | 32 | 0 |
| fast | 16 | 16 |
| smart | 32 | 0 |

## Overall Metrics

- Total runs: 80
- Latency (ms): p50=333.85, p95=546.30, p99=2637.81, mean=329.33
- String match rate: 0.000
- Context detection accuracy: n/a
- Tone accuracy: n/a

## Results by Tier

| Tier | Precision | Recall | F1 | FP Rate | Str Match | Items | Latency P50 |
|------|-----------|--------|-----|---------|-----------|-------|-------------|
| better | 0.538 | 0.538 | 0.538 | 0.600 | 0.000 | 32 | 369.95 |
| fast | 0.700 | 0.778 | 0.737 | 0.273 | 0.000 | 16 | 3.57 |
| smart | 0.538 | 0.538 | 0.538 | 0.600 | 0.000 | 32 | 361.50 |

## Semantic Match Score (MiniLM cosine similarity)

| Tier | Mean sim | n scored | Gold ≥0.95 | Silver 0.80–0.95 | Bronze 0.60–0.80 | Miss <0.60 |
|------|----------|----------|------------|------------------|------------------|------------|
| better | n/a | 0 | — | — | — | — |
| fast | n/a | 0 | — | — | — | — |
| smart | n/a | 0 | — | — | — | — |

## Results by Input Type

| Input Type | Precision | Recall | F1 | FP Rate | Items | Latency P50 |
|------------|-----------|--------|-----|---------|-------|-------------|
| ai_chat | 0.500 | 0.222 | 0.308 | 0.400 | 24 | 332.51 |
| email | 0.722 | 0.542 | 0.619 | 0.357 | 24 | 309.15 |
| github | 0.467 | 0.467 | 0.467 | 0.571 | 24 | 404.12 |
| slack | 0.524 | 0.500 | 0.512 | 0.769 | 24 | 357.18 |

## Results by Error Type

| Error Type | Precision | Recall | F1 | Str Match | Items |
|------------|-----------|--------|-----|-----------|-------|
| unknown | 0.565 | 0.443 | 0.496 | 0.000 | 96 |

## Context Detection Accuracy

- Accuracy: n/a
- Eligible runs (hint omitted): 0

## Tone Accuracy

- Accuracy: n/a
- Tone-task runs: 0
