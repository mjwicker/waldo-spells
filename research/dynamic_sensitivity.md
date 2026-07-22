# Dynamic Grammar Sensitivity by Register (Phase A)

**Task**: T-SPELLS-DYN-SENSE-1  
**Date**: 2026-07-21  
**Author**: Grok  
**Scope**: Research note only (≤2 pages). Phase B product code **not** started.  
**Related**: `research/context_detection.md` (DOM skip/route signals); harness
`input_type` stratification; cycle results with `ai_chat` F1 lag.

---

## 1. Problem

Waldo Spells currently optimizes for a single notion of “correct English.” Real
users type in different **registers** (formality / channel norms):

| Register (product name) | Typical surface | User expectation |
|-------------------------|-----------------|------------------|
| **Formal / form** | Email, cover letter, HR portal, legal form prose | High sensitivity: spelling, agreement, punctuation, tone polish welcome |
| **Chat** | Slack, Discord, Teams, AI chat boxes | Medium–low: fix clear typos; do **not** nag on fragments, emoji, slang, missing periods |
| **SMS / mobile short** | iMessage-style, Twitter/X compose, SMS web UIs | Lowest: only high-confidence spelling; contractions and abbreviations are intentional |

If sensitivity is constant, two failure modes appear:

1. **Over-correction (chat/SMS)** — underlines that feel pedantic → users disable Spells.
2. **Under-correction (formal)** — miss agreement / homophones that matter in email.

Harness evidence (motivation, not a new claim): mid-2026 runs showed **`ai_chat` F1 ≈ 0.087**
while `email` / `slack` scored higher on the same tier (e.g. 2026-06-18 better-tier slice:
ai_chat 0.087 vs email 0.343 vs slack 0.412). Later CT2/smart-inclusive runs improved
ai_chat (≈0.31) but the **gap by register remains real**. That is a product-design
problem, not only a model-capacity problem.

---

## 2. What “sensitivity” means (definition)

Not a new model. Three knobs that can vary by register:

| Knob | Formal | Chat | SMS |
|------|--------|------|-----|
| **Error classes enabled** | spelling + grammar + style/tone | spelling + high-confidence grammar | spelling only (optional) |
| **Confidence / rank threshold** | lower bar (more suggestions) | higher bar | highest bar |
| **Presentation** | inline + rewrite panel | inline only, fewer badges | badge-only or on-demand |

Related but **different** from existing context detection:

- `context_detection.md` answers **whether to run at all** (password → SKIP, code → SKIP).
- Dynamic sensitivity answers **how aggressive to be when we do run**.

Do not conflate skip-list with register thresholds.

---

## 3. Detection signals (reuse, don’t reinvent)

Phase A recommendation: map registers from signals Spells already (or nearly) has:

| Signal | Formal | Chat | SMS |
|--------|--------|------|-----|
| Host / path patterns | mail.google.com, outlook, *.workday.* | app.slack.com, discord.com, chatgpt.com* | messages.google.com, web.whatsapp.com |
| Element type | long `<textarea>`, large contenteditable | chat composer classes, `#prompt-textarea` | short single-line, `inputmode="text"` + mobile UA |
| Length / shape | multi-sentence, greeting/sign-off | short turns, @mentions | ≤160–280 chars, few spaces |
| Explicit user override | future: “Always formal on this site” | same | same |

\*AI chat may remain **SKIP-by-default** for product policy (Grammarly-like; see
context_detection.md §3). If user opts in, treat as **chat** register, not formal.

Corpus `input_type` today: `email`, `slack`, `github`, `ai_chat`, `password`, `code`.
That is a good seed taxonomy; SMS is **missing** as a first-class label (gap for Phase B
harness work).

---

## 4. Why product code is not ready (Phase B gate)

Phase B should **not** ship threshold wiring until these are true:

1. **Register enum locked** — at least `{formal, chat, sms, code, skip}` with detection
   ownership (content script vs wrapper).
2. **Per-register acceptance tests** — harness rows tagged by register; report F1 **and**
   false-positive rate **per register** (overall F1 alone hides chat pedantry).
3. **SMS slice exists** — even 8–16 synthetic items; otherwise “SMS sensitivity” is vapor.
4. **User override story** — site-level or field-level “check harder / check softer”
   so bad auto-detect is recoverable without uninstall.
5. **Non-goal respected** — must not block Spells v1.0 AMO publish.

Until then, shipping knobs would be speculative tuning with no gold labels.

**Phase A conclusion: useful direction; product implementation not yet.**

---

## 5. Phase B stubs (design only — do not implement now)

When reopened, preferred shape:

### 5.1 Enum + defaults (extension / content script)

```text
Register = formal | chat | sms | code | skip
DEFAULT_SENSITIVITY = {
  formal: { classes: [spelling, grammar, style], min_conf: 0.35 },
  chat:   { classes: [spelling, grammar],        min_conf: 0.60 },
  sms:    { classes: [spelling],                 min_conf: 0.80 },
  code:   skip,
  skip:   skip,
}
```

Numbers are **placeholders** — set only after stratified harness runs.

### 5.2 Harness

- Extend `corpus.jsonl` with `input_type: "sms"` (and optionally `register` alias).
- `metrics` / summary already break out by `input_type` — keep that; add explicit
  “sensitivity profile applied” column when router gains profiles.
- Target narrative metric: reduce chat/SMS **FP rate** without tanking email recall.

### 5.3 Wrapper / tier_router

- Optional: pass `register` into backends that support `context_hint` (today many ignore it).
- Do **not** invent per-register model loads; same tier, different filter/threshold.

### 5.4 Out of scope for first prototype

- Full style/tone LLM rewrite by register (Smart tier already optional).
- Learning personal register from history (post-v1.0 privacy surface).
- Replacing skip rules for password/PII.

---

## 6. Recommendation

| Phase | Status | Action |
|-------|--------|--------|
| **A — research note** | ✅ this file | Form vs chat vs SMS framed; harness gap named |
| **B — product** | **Not yet** | Stubs only (§5). Reopen when SMS corpus + override UX + per-register metrics exist |
| **v1.0** | Unblocked | Dynamic sensitivity is post-v1.0 polish, not a publish gate |

**One-line closeout**: Phase A complete; Phase B deferred with design stubs — no
extension/wrapper code in this task.
