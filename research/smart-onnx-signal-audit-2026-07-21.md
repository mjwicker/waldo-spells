# T-SPELLS-SMART-ONNX — Promotion Signal Audit (2026-07-21)

**Project**: WaldoSpells — Smart tier Option 1 (in-browser Phi-3 ONNX)  
**Type**: Signal audit only — **no product implementation**  
**Author**: Grok  
**Related**: `research/phi3-onnx-smart-tier.md` (2026-06-27 Hermes viability report);  
`Wiki/research/subjects.md` (Transformers.js T-SPELLS-SMART-ONNX row);  
`Wiki/reports/2026-07-10-research-scan.md` (prior 1/3 finding)

---

## Purpose

Per task-queue strategy lock (2026-07-19): re-check the three promotion signals.
If fewer than 3/3 fire, close the pull as **signal audit only** and do **not** implement
the ~2.3GB browser path.

This note supersedes optimistic gate language in the June Hermes report for **promotion
decisions**. That report remains useful for RQ memory/download/latency analysis; it does
**not** clear implementation.

---

## Signal table (task-queue framing)

| # | Signal | Status 2026-07-21 | Evidence |
|---|--------|-------------------|----------|
| 1 | ONNX Runtime Web v1.27.0 WebGPU EP | ✅ | `onnxruntime-web` npm **latest = 1.27.0** (stable dist-tag). Roadmap already recorded WebGPU EP as production-ready at this version. Dev stream shows `1.28.0-dev.*` only — no newer stable required for this gate. |
| 2 | transformers.js `text-generation` WASM **stable** | ⚪ | Local clone `@huggingface/transformers` **v4.2.0** @ `353007b`. `TextGenerationPipeline` / `"text-generation"` **exist** in `packages/transformers/src/pipelines.js`. Recent commits (COS origins, Safari 26 WebGPU enable, HRM-Text) do **not** include an explicit changelog/release note that marks text-generation WASM as production-stable. Pipeline present ≠ stability announcement. |
| 3 | Third signal — bench **or** clear upstream readiness | ⚪ | No Waldo-owned browser bench of Phi-3-mini INT4 on mid-CPU for a 50-word rewrite. Community/Microsoft CPU numbers in the June report are **not** accepted as a Spells promotion bench. Phi-3 ONNX INT4 weights still exist on HF (`microsoft/Phi-3-mini-4k-instruct-onnx`, INT4 under `cpu_and_mobile/`) — useful infrastructure, **not** by itself a third green for ship. |

**Score: 1 / 3** (only runtime WebGPU/ORT signal green).

---

## Cross-walk: research-registry framing

Subjects / research skill historically use a slightly different triple:

| Registry signal | Status | Notes |
|-----------------|--------|-------|
| (A) `text-generation` WASM stable in changelog | ⚪ | Same as task signal 2 |
| (B) Phi-3-mini-4k-instruct ONNX INT4 on HF | ✅ | Model card live; INT4 onnx + `.onnx.data` present |
| (C) Community report &lt;15s 50-word gen mid-CPU | ⚪ | Not re-verified; no Spells harness run in-browser |

Under **registry** framing: also **1 / 3** if ORT is treated as runtime tailwind rather than one of the three model/pipeline signals — or **2 / 3** if counting (B) Phi-3 weights separately while still missing (A) and (C). Either way: **not 3/3**, so **do not implement**.

---

## Explicit non-goals this pull

- Do **not** ship Phi-3 ONNX download / Cache API UX
- Do **not** replace Edge tier or CT2/llama Smart paths
- Do **not** treat the June Hermes “GATE CLEARED / all 3 confirmed” summary as current promotion truth (later scans 2026-07-10/11 already walked that back to 1/3)

---

## Product implication

| Path | Status |
|------|--------|
| Option 1 — in-browser Phi-3 ONNX (~2.3GB) | **Blocked** on upstream + bench signals |
| Option 2 — llama-server Smart | Shipped path (fallback) |
| Option 3 — CT2 in-process Smart | Wired / preferred Smart where available |

Option 1 remains a **monitor-upstream** research track. Next promotion check: explicit
transformers.js release language on WASM/WebGPU text-generation stability **and** a
Waldo-run latency/F1 note (even smoke-scale) before any implement task is reopened.

---

## Re-check recipe (next agent)

```bash
# 1) ORT stable
curl -sL https://registry.npmjs.org/onnxruntime-web/latest | python3 -c "import sys,json; print(json.load(sys.stdin)['version'])"

# 2) transformers.js
git -C Wiki/repos/transformers.js pull --ff-only
git -C Wiki/repos/transformers.js log --oneline -20
# require explicit stable language in release notes / CHANGELOG — not only pipeline symbol

# 3) bench or documented community mid-CPU <15s for 50-word gen; prefer Spells harness smoke
```

**Promote only at 3/3.** Until then: audit-only closes are correct.

---

## Verdict

**&lt;3/3 → T-SPELLS-SMART-ONNX closed as signal audit only (2026-07-21).**  
Implementation deferred. Honest score: **1/3** under task-queue framing.
