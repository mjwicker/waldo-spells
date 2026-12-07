---
title: Harper harness peer-tier (Fast/Edge 1:1)
created: 2026-07-11
type: research
tags: [waldo-spells, harper, harness]
---

# Harper vs Spells Fast/Edge — harness comparison

## Why

[Harper](https://github.com/Automattic/harper) (Apache-2.0) is an offline English **rule/pattern linter** with WASM + browser extensions. Research scan 2026-07-10 FIRED a bake-off against Spells Edge/Fast. This note is the install + harness path; numbers land in `harness/results/` after a run.

## Install (done on 6-core desktop)

```bash
# Release binary (preferred)
mkdir -p WaldoSpells/tools/harper
curl -sL -o /tmp/harper-cli.tar.gz \
  https://github.com/Automattic/harper/releases/download/v2.6.0/harper-cli-x86_64-unknown-linux-gnu.tar.gz
tar -xzf /tmp/harper-cli.tar.gz -C WaldoSpells/tools/harper
# binary: WaldoSpells/tools/harper/harper-cli (~55 MB)
```

Override path: `export HARPER_CLI=/path/to/harper-cli`.

## Size (static)

| Artifact | Approx size |
|---|---|
| `harper-cli` v2.6.0 linux x86_64 | ~55 MB |
| Spells Edge CoLA ONNX INT8 | ~ tens of MB (see models/bert-cola-onnx) |
| Fast (pyenchant + system dict) | system packages |

## How it plugs into the harness

- Module: `harness/harper_backend.py`
- Tier name: **`harper`** (harness-only; **not** in `wrapper/tier_router.py`)
- Tasks:
  - `span_correction` → lint spans as `Correction`
  - `grammar` → any lint → `unacceptable`, else `acceptable`
  - `tone` → `tier_not_applicable`

## Run

```bash
cd WaldoSpells
./run_harness.sh --tiers fast,harper,edge
# or with pytest unit smoke:
cd harness && ../venv/bin/python -m pytest test_harper_backend.py -q
```

## CLI probe

```bash
./tools/harper/harper-cli lint --format json --quiet "This is an test."
# exit 1 when lints found (expected); JSON on stdout
```

## Product decision (after numbers)

Do **not** replace production Fast until:

1. F1 / usefulness vs Fast on span_correction is known  
2. Grammar-label F1 vs Edge CoLA is known  
3. Latency p50 under Spells Edge target (&lt;500 ms sentence) is confirmed  
4. Bundle/AMO implications of shipping Harper WASM vs ONNX are reviewed separately  

## Related

- Task: `T-SPELLS-HARPER-1` in maintainer notes (private)
- Subjects: Harper row in the maintainer research registry (private)
- Report: maintainer notes (private)

## First harness run (2026-07-11) — sample 20

Command: `./run_harness.sh --tiers fast,harper,edge --sample 20`  
Results: `harness/results/20260711T204051/`

| Tier | F1 | Precision | Recall | FP rate | Latency p50 (ms) | Items ran |
|------|-----|-----------|--------|---------|------------------|-----------|
| **fast** | 0.408 | 0.714 | 0.286 | 0.129 | **1.9** | 56 |
| **harper** | 0.410 | 0.714 | 0.287 | **0.526** | **551** | 72 |
| edge | 0.000 | 0.000 | 0.000 | 0.000 | 6.3 | 20 (mostly skipped / grammar path) |

### Interpretation

- **Usefulness (F1 on span-style items):** Harper ≈ Fast on this sample (0.410 vs 0.408) — not a free win, but competitive as a peer.
- **False positives:** Harper much higher FP rate (0.53 vs 0.13) — rule engine is noisier for this corpus.
- **Latency:** Harper p50 ~550 ms is **process-spawn + cold lint**, not pure WASM in-page cost. Fair browser comparison needs harper.js in-process or a long-lived worker; do not treat 550 ms as the extension UX number.
- **Binary size:** harper-cli ~55 MB (vs system enchant for Fast).

### Next steps

1. Optional: warm/daemonize CLI or use harper.js for latency-fair Edge comparison.  
2. Product: keep Fast as production spell path until FP rate is addressed or rules are tuned (`--ignore` / dialect).  
3. Full corpus run when convenient (`--full` without sample) for more stable F1.

