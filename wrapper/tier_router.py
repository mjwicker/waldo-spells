"""Route requests to the appropriate backend tier."""

import time

import llama_backend
import nuspell_backend
import t5_backend
import t5_smart_backend
from protocol import Request, Response

from logging_utils import WaldoSpellsLogger

logger = WaldoSpellsLogger("tier_router")

# Map tier names to backend modules.
# "mid" is an alias for t5_backend — used as the Smart-tier degradation target
# when hardware is constrained.  It is intentionally separate from "better" so
# callers can express "I want the mid-level tier" without knowing about the
# internal tier rename history.
#
# T-SPELLS-SMART-CT2-WIRE (2026-07-16): Smart prefers in-process CT2 T5-base
# (t5_smart_backend) when CT2_SMART_MODEL_PATH is configured and loadable.
# Falls back to llama_backend (Phi-4-mini / SMART_MODEL_*) when CT2 is missing,
# then to Mid when neither can run. See research/ct2-smart-tier.md § Results.
TIER_MAP = {
    "fast": nuspell_backend,
    "mid": t5_backend,
    "better": t5_backend,
    # Placeholder only — smart resolution is dynamic in route()
    "smart": t5_smart_backend,
}


def _resolve_smart_backend():
    """Prefer CT2 smart, then llama smart, else None (caller degrades to mid)."""
    if t5_smart_backend.is_available():
        logger.info("Smart tier: using t5_smart_backend (CT2 in-process)")
        return t5_smart_backend, "smart"
    if llama_backend.is_available() and llama_backend.is_smart_hardware_ok():
        logger.info("Smart tier: CT2 unavailable — using llama_backend")
        return llama_backend, "smart"
    if llama_backend.is_available() and not llama_backend.is_smart_hardware_ok():
        logger.info(
            "Smart tier: llama needs more RAM and CT2 unavailable — routing to Mid"
        )
        return None, "mid"
    logger.warn("Smart tier: no CT2 and no llama backend — routing to Mid")
    return None, "mid"


def resolved_model(tier: str) -> str:
    """Describe the backend and model a tier would resolve to, as one string.

    Reporting helper (T-SPELLS-TIER-MODEL-SPLIT-1): harness.report prints this
    per tier so a Better-vs-Smart comparison states which checkpoints it
    actually measured. It mirrors route()'s resolution but does not run a
    backend. Smart resolution reuses _resolve_smart_backend(), so the string
    reflects the same fallback chain route() would take.
    """
    tier = tier.lower()
    if tier == "smart":
        backend, resolved_tier = _resolve_smart_backend()
        if backend is None:
            backend = t5_backend
            prefix = f"smart->{resolved_tier} t5_backend"
        else:
            prefix = f"smart {backend.__name__}"
    elif tier in TIER_MAP:
        backend = TIER_MAP[tier]
        prefix = f"{tier} {backend.__name__}"
    else:
        return f"{tier} invalid_tier"

    if backend is t5_backend or backend is t5_smart_backend:
        path = backend.resolved_model_path()
    elif backend is llama_backend:
        path = llama_backend._model_path()
    else:
        # nuspell_backend: dictionary-based, no model file.
        return f"{prefix}: (no model file)"
    return f"{prefix}: {path if path else '(model not found)'}"


def route(request: Request) -> Response:
    """
    Route a request to the appropriate backend.

    Smart tier resolution (T-SPELLS-SMART-CT2-WIRE):
      1. t5_smart_backend if CT2 smart model is available (no 8GB RAM gate)
      2. else llama_backend if available and is_smart_hardware_ok()
      3. else Mid (t5_backend)

    Args:
        request: The incoming request.

    Returns:
        Response with corrections or error message.
    """
    tier = request.tier.lower()
    start_time = time.perf_counter()

    backend = None
    if tier == "smart":
        backend, tier = _resolve_smart_backend()
        if backend is None:
            tier = "mid"
            backend = t5_backend
    elif tier not in TIER_MAP:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return Response(
            request_id=request.request_id,
            tier_used=tier,
            corrections=[],
            latency_ms=elapsed_ms,
            error=f"invalid_tier: {tier}",
        )
    else:
        backend = TIER_MAP[tier]

    # Check if backend is available
    if not backend.is_available():
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return Response(
            request_id=request.request_id,
            tier_used=tier,
            corrections=[],
            latency_ms=elapsed_ms,
            error=f"tier_unavailable: {tier}",
        )

    # Run the backend
    try:
        corrections = backend.correct(request.text, request.context_hint)
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return Response(
            request_id=request.request_id,
            tier_used=tier,
            corrections=corrections,
            latency_ms=elapsed_ms,
            error=None,
        )
    except Exception as e:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.error(f"backend_error tier={tier}: {type(e).__name__}: {e}", exc_info=True)
        return Response(
            request_id=request.request_id,
            tier_used=tier,
            corrections=[],
            latency_ms=elapsed_ms,
            error=f"backend_error: {type(e).__name__}: {str(e)}",
        )
