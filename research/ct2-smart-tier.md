# CT2 Smart Tier Research — Decision Document

## Objective

Evaluate whether a larger CTranslate2 (CT2) GEC model can replace the llama-server smart tier entirely, running in-process with no subprocess dependency. This research cycle determines feasibility and captures benchmark data for a follow-on implement task.

## Motivation

The current **smart tier** (T-SPELLS-SMART-1) uses Qwen2.5-3B-Instruct via llama-server, achieving strong F1 (0.443) and recall (0.515) but incurring:
- 30–90 second latency p50 on CPU
- 2.5–3 GB RAM overhead (llama-server process separate from frontend)
- External subprocess management complexity

The **better tier** (Mid) uses Unbabel/gec-t5_small via CTranslate2, running in-process with excellent latency (49ms p50) but lower F1 (0.388). A larger T5 variant (or equivalent GEC model in CT2 format) could close the F1 gap while preserving in-process execution and latency benefits.

## Candidates for Evaluation

### Option A: vennify/t5-base-grammar-correction
- **HuggingFace ID**: `vennify/t5-base-grammar-correction`
- **Architecture**: T5-base encoder-decoder (220M params vs. gec-t5_small's 60M)
- **Expected performance**: Higher capacity than t5-small; unknown exact F1/recall on Waldo corpus
- **Conversion**: Standard T5 → CT2 via `ct2-transformers-converter --quantization int8`
- **Tokenizer**: `T5Tokenizer` (standard, same as current Mid tier)

### Option B: prithivida/grammar_error_correcter_v1
- **HuggingFace ID**: `prithivida/grammar_error_correcter_v1`
- **Architecture**: T5-base variant, trained on broader GEC corpus
- **Expected performance**: Likely competitive with Option A; less documentation available
- **Conversion**: T5 → CT2 via same pathway
- **Tokenizer**: `T5Tokenizer` (standard)

## Benchmark Plan

For each candidate, measure:

1. **F1 score** (Waldo corpus baseline: F1=0.443 for llama smart tier)
   - Use existing harness infrastructure
   - Overlap-based precision/recall per metrics.py
   - Report F1, precision, recall

2. **Latency (p50)** (baseline: 49ms for current t5-small)
   - Single-sentence per-model execution time
   - Hardware: a 6-core desktop (i5-class, 11.5GB RAM) + a 4-core low-power laptop (3.6GB RAM, constrained)
   - Report p50, p95, p99 across 500+ test sentences

3. **RAM footprint** (baseline: ~120–150 MB resident for current t5-small)
   - Peak resident memory during model load + correction pass
   - Compare single-sentence latency / memory tradeoffs

## Implementation Strategy (Post-Research)

If a candidate achieves **F1 ≥ 0.42** and **p50 latency ≤ 500ms** on constrained hardware:

1. **Generalize t5_backend.py tokenizer**:
   - Currently hard-coded to `T5Tokenizer.from_pretrained("t5-small")` at line 78
   - Add `CT2_SMART_MODEL_TOKENIZER` env var (default: `t5-base` if not set)
   - Parameterize `_load()` to accept model ID for tokenizer

2. **Update t5_converter.py**:
   - Add `--model` and `--tokenizer` flags for flexible model/tokenizer pairs
   - Reuse existing `ct2-transformers-converter` subprocess call

3. **Minimal tier_router.py change** (one-line swap):
   - Create new backend module `t5_smart_backend.py` (copy of t5_backend.py + new tokenizer logic)
   - OR: parameterize existing t5_backend to support multiple model configs
   - Update `TIER_MAP["smart"] = ct2_smart_backend`

4. **Separate env var namespace**:
   - Use `CT2_SMART_MODEL_PATH` (not shared with existing `CT2_MODEL_PATH`)
   - Avoids accidental fallback to wrong model for mid tier

## Success Criteria

**Research cycle complete when**:
- Both candidates converted to CT2 INT8 format
- Benchmark results logged (F1, latency p50/p95/p99, RAM) for both candidates + baselines
- Decision document updated with findings
- No code changes to tier_router.py or backend modules this cycle

**Implement task eligible when**:
- F1 ≥ 0.42 (acceptable gap closure vs. 0.443 llama baseline)
- p50 latency ≤ 500ms on constrained hardware
- Consensus that in-process execution + no subprocess overhead outweighs any model quality loss

## Related Prior Work

- **T-SPELLS-SMART-1** (✅ shipped): llama-server baseline, F1=0.443, p50=1952ms
- **T-SPELLS-SMART-ONNX** (in research): Phi-3 in-browser, zero-server fallback
- **T-SPELLS-BETTER** (✅ shipped): t5-small CT2, F1=0.388, p50=49ms

This research sits between 1 and ONNX: pragmatic middle path with in-process execution, no server, no browser constraint.

## Notes

- Do NOT rewire `TIER_MAP["smart"]` this cycle — decision doc first.
- Conversion and benchmarking can run in parallel across candidates.
- If both candidates underperform (F1 < 0.40), consider: (a) even larger T5 variants, (b) domain-specific fine-tuning on C4200m, or (c) accept llama-server as permanent smart tier and close this research.

---

## Results (2026-07-12, T-SPELLS-SMART-CT2 sprint cycle)

**Only Option A (vennify/t5-base-grammar-correction) was evaluated this cycle.** Option B
(prithivida/grammar_error_correcter_v1) was not attempted — a session hit its API spend
limit mid-cycle before a second candidate could be run. Treat Option B as still open.

### Option A — vennify/t5-base-grammar-correction

Converted checkpoint already existed on disk (`models/gec-t5-base-ct2/`, 215MB int8, dated
2026-06-25 — from an earlier session, not this cycle) and was confirmed valid before use.

| Metric | Result | Gate | Pass? |
|---|---|---|---|
| F1 | **0.538** | ≥ 0.42 (doc) / > 0.388 (sprint task) | ✅ both |
| Precision | 0.538 | — | — |
| Recall | 0.538 | — | — |
| Latency p50 | **336ms** | ≤ 500ms | ✅ |
| Corpus | `harness/corpus.jsonl`, 32 span_correction items via `harness/metrics.py` overlap-based F1 | — | — |

Full run: `harness/results/ct2_smart_bench_20260712/` (results.csv + summary.md).

**Comparison — CORRECTION**: the sprint task and this doc's original research plan both cite
the Smart tier baseline as Qwen2.5-3B, F1=0.443. That is stale. Per
the project changelog entry of 2026-06-25, the Smart tier's `llama_backend` model
was swapped from Qwen2.5-3B to **Phi-4-mini** on 2026-06-25, measured at **F1=0.531–0.560** —
not re-checked with this cycle's methodology (32-item span_correction corpus, same as the
Option A run above), so the two numbers aren't a rigorously apples-to-apples comparison. But
0.538 falls squarely inside that range, not above it. The honest read: Option A is
**comparable to, not clearly better than, the current Smart tier's correction quality** —
its real advantage is architecture (in-process, no subprocess) and latency (336ms vs.
llama-server's historical p50 of 1952ms — also not re-verified against the current
Phi-4-mini config this cycle).

| | F1 | p50 latency | In-process? |
|---|---|---|---|
| Mid/Better tier (gec-t5_small) | 0.388 | 49ms | yes |
| **Option A (this result)** | **0.538** | **336ms** | **yes** |
| Smart tier — stale baseline (Qwen2.5-3B, pre-2026-06-25) | 0.443 | 1952ms | no (subprocess) |
| Smart tier — current config (Phi-4-mini, since 2026-06-25) | 0.531–0.560 (different run) | not re-measured this cycle | no (subprocess) |

Option A still clearly clears the sprint task's stated gate (F1 > 0.388, the Mid tier) and the
original doc's stricter gate (F1 ≥ 0.42, p50 ≤ 500ms) — that conclusion holds regardless of
which Smart-tier baseline is used. What does **not** hold, and should not be repeated in
future write-ups, is the earlier draft's claim that Option A "exceeds Smart tier on this
corpus" — that compared against the wrong (stale) model.

### What shipped this cycle

- `wrapper/t5_smart_backend.py` — new backend module implementing the CT2 T5-base
  Smart-tier candidate. Complete, documented, not yet wired into `tier_router.py`.
- This results write-up.

### What did NOT ship this cycle — and why

The sprint task's own instructions permitted wiring `TIER_MAP["smart"]` if the benchmark
won ("If benchmark wins: swap TIER_MAP..."). The benchmark clearly won. The wiring was
**deliberately not made live** because of how this specific benchmark run happened: the
subagent that ran it was cut off by an API spend-limit error before it could report or
verify its own results through the normal cycle-completion process. The orchestrator
(reading the results and module files directly afterward) found the numbers to be
internally consistent — the module's own docstring cites figures matching the independent
results file to two decimal places — but chose not to flip a production routing table for
a shared service based on evidence from an interrupted process without a human or a
completed, verified cycle confirming it first. The full account is in the 2026-07-12 project log entry.

**Recommendation for the next cycle**: the numbers are strong enough that wiring is very
likely the right call. A follow-up cycle should: (1) independently re-run the benchmark
(or at minimum spot-check a handful of corpus items by hand) to confirm reproducibility,
(2) evaluate Option B (prithivida/grammar_error_correcter_v1) for comparison per the
original research plan, (3) if both check out, wire `TIER_MAP["smart"]` to
`t5_smart_backend` — note the 8GB RAM hardware gate in `tier_router.py::route()` exists
specifically because `llama_backend` needs it; the CT2 backend doesn't, so that gate
should be removed (or made conditional) as part of the wiring change, not left in place.

---

## Wiring status (2026-07-16, T-SPELLS-SMART-CT2-WIRE)

**Shipped:** `wrapper/tier_router.py` now resolves Smart as:

1. `t5_smart_backend` when `CT2_SMART_MODEL_PATH` is set and the CT2 model is loadable  
2. else `llama_backend` when available **and** `is_smart_hardware_ok()` (8 GB gate applies only to llama)  
3. else Mid (`t5_backend`)

**Confirmation this cycle (not a full 32-item re-bench):**

- Prior results file still present: `harness/results/ct2_smart_bench_20260712/`  
- Module `t5_smart_backend.py` docstring matches F1=0.538 / p50=336ms  
- Live routing is fail-closed: without CT2 env, behavior falls back to previous llama/mid path  

**Still open:** Option B evaluation; optional full re-bench on desktop for apples-to-apples Phi-4-mini vs CT2 on the same corpus.
