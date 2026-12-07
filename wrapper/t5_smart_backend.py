"""Smart tier: in-process CTranslate2 T5-base GEC backend (T-SPELLS-SMART-CT2).

This is the CT2 counterpart to llama_backend for the Smart tier. It runs a
T5-base-class grammar-correction model (converted to CTranslate2 INT8) fully
in-process — no subprocess, no server, no port to manage.

Benchmark (2026-07-12, harness/corpus.jsonl, 32 span_correction items,
harness/metrics.py overlap-based F1 — see research/ct2-smart-tier.md § Results
for the full write-up, including a correction to an earlier draft comparison):
    F1=0.538, precision=0.538, recall=0.538, latency p50=336ms
  vs. Mid tier gate (Unbabel/gec-t5_small): F1=0.388 — this result clears it
  vs. current llama-server Smart tier (Phi-4-mini, since 2026-06-25):
      F1=0.531-0.560 (different run/methodology) — comparable, not a clear win.
      The stale Qwen2.5-3B baseline (F1=0.443) some earlier notes cite predates
      the 2026-06-25 model swap; do not use it for comparison.

Uses a SEPARATE env var namespace from wrapper/t5_backend.py (Mid/Better tier)
so the two tiers can point at different model checkpoints independently:

Setup:
  1. Install dependencies (shared with t5_backend.py):
       pip install ctranslate2 transformers sentencepiece
  2. Convert model (one-time):
       ct2-transformers-converter --model vennify/t5-base-grammar-correction \
           --output_dir ./models/gec-t5-base-ct2 --quantization int8
  3. Set env vars:
       export CT2_SMART_MODEL_PATH=/absolute/path/to/models/gec-t5-base-ct2
       export CT2_SMART_TOKENIZER_ID=t5-base  # optional; defaults to t5-base

Environment variables:
  CT2_SMART_MODEL_PATH     — path to converted CTranslate2 model directory (required)
  CT2_SMART_TOKENIZER_ID   — HuggingFace T5 tokenizer ID (default: t5-base)
"""

import os
from typing import List, Optional, Tuple

from protocol import Correction
from t5_backend import _diff_to_corrections
from logging_utils import WaldoSpellsLogger

logger = WaldoSpellsLogger("t5_smart_backend")

_INSTALL_HINT = (
    "Smart-tier CT2 backend unavailable.\n"
    "Install:  pip install ctranslate2 transformers sentencepiece\n"
    "Convert:  ct2-transformers-converter --model vennify/t5-base-grammar-correction "
    "--output_dir ./models/gec-t5-base-ct2 --quantization int8\n"
    "Activate: export CT2_SMART_MODEL_PATH=/path/to/models/gec-t5-base-ct2\n"
    "Optional: export CT2_SMART_TOKENIZER_ID=t5-base (default: t5-base)"
)

# Lazy-loaded singletons; kept independent from t5_backend's so Mid/Better and
# Smart tiers can run different checkpoints concurrently without collision.
_translator = None
_tokenizer = None


def _ct2_model_path() -> Optional[str]:
    """Resolve CT2 smart model dir: env first, then repo models/gec-t5-base-ct2."""
    candidates: list[str] = []
    env = os.environ.get("CT2_SMART_MODEL_PATH")
    if env:
        candidates.append(env)
    # Default: WaldoSpells/models/gec-t5-base-ct2 next to wrapper/
    _repo_models = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "models", "gec-t5-base-ct2")
    )
    candidates.append(_repo_models)

    for path in candidates:
        if path and os.path.isdir(path) and os.path.isfile(os.path.join(path, "model.bin")):
            return path
    return None


def resolved_model_path() -> Optional[str]:
    """Public view of the model directory this backend would load, or None.

    Used by tier_router.resolved_model() so harness reports can print which
    checkpoint the Smart tier resolved to (T-SPELLS-TIER-MODEL-SPLIT-1). With
    CT2_SMART_MODEL_PATH unset this is the repo default models/gec-t5-base-ct2,
    which is intentionally a different checkpoint from the Better tier's
    models/gec-t5_small-ct2.
    """
    return _ct2_model_path()


def is_available() -> bool:
    """True only when ctranslate2, transformers, and CT2_SMART_MODEL_PATH are all present."""
    try:
        import ctranslate2  # noqa: F401
    except ImportError:
        logger.warn("unavailable: ctranslate2 not installed")
        return False
    try:
        import transformers  # noqa: F401
    except ImportError:
        logger.warn("unavailable: transformers not installed")
        return False
    if not _ct2_model_path():
        path_val = os.environ.get("CT2_SMART_MODEL_PATH", "(not set)")
        logger.warn(
            f"unavailable: CT2_SMART_MODEL_PATH={path_val} "
            "not found or missing model.bin"
        )
        return False
    return True


def _ct2_tokenizer_id() -> str:
    """Get tokenizer ID from environment or use default t5-base."""
    return os.environ.get("CT2_SMART_TOKENIZER_ID", "t5-base")


def _load() -> Tuple[object, object]:
    """Lazy-load translator and tokenizer; cache as module-level singletons."""
    global _translator, _tokenizer
    if _translator is None:
        import ctranslate2
        from transformers import T5Tokenizer
        model_path = _ct2_model_path()
        tokenizer_id = _ct2_tokenizer_id()
        logger.info(f"Loading CTranslate2 Smart-tier T5 model from {model_path}")
        logger.info(f"Loading T5 tokenizer from {tokenizer_id}")
        _translator = ctranslate2.Translator(model_path, device="cpu", compute_type="int8")
        _tokenizer = T5Tokenizer.from_pretrained(tokenizer_id)
    return _translator, _tokenizer


def correct(text: str, context_hint: Optional[str] = None) -> List[Correction]:
    """
    Grammar correction via a T5-base-class GEC model through CTranslate2.

    Raises RuntimeError if not available (is_available() is False).
    Returns Correction objects derived from diffing input vs model output.
    """
    if not is_available():
        raise RuntimeError(_INSTALL_HINT)

    translator, tokenizer = _load()

    input_text = f"gec: {text}"
    tokens = tokenizer.convert_ids_to_tokens(tokenizer.encode(input_text))

    results = translator.translate_batch([tokens])
    output_tokens = results[0].hypotheses[0]
    corrected = tokenizer.convert_tokens_to_string(output_tokens)

    return _diff_to_corrections(text, corrected)
