"""Route requests to the appropriate backend tier."""

import time

import llama_backend
import nuspell_backend
import t5_backend
from protocol import Request, Response

from logging_utils import WaldoSpellsLogger

logger = WaldoSpellsLogger("tier_router")

# Map tier names to backend modules.
# "mid" is an alias for t5_backend — used as the Smart-tier degradation target
# when hardware is constrained.  It is intentionally separate from "better" so
# callers can express "I want the mid-level tier" without knowing about the
# internal tier rename history.
TIER_MAP = {
    "fast": nuspell_backend,
    "mid": t5_backend,
    "better": t5_backend,
    "smart": llama_backend,
}


def route(request: Request) -> Response:
    """
    Route a request to the appropriate backend.

    Includes a hardware gate for the Smart tier: if available RAM is below
    8 GB, the request is silently redirected to Mid tier so callers never
    have to handle constrained-hardware detection themselves.

    Args:
        request: The incoming request.

    Returns:
        Response with corrections or error message.
    """
    tier = request.tier.lower()
    start_time = time.perf_counter()

    # Hardware gate: redirect Smart → Mid on constrained hardware.
    # Checked before the tier-validity check so "smart" never reaches
    # llama_backend on a machine that cannot support it.
    if tier == "smart" and not llama_backend.is_smart_hardware_ok():
        logger.info(
            "Smart tier requires 8 GB available RAM — "
            "routing to Mid tier (Smart tier requires 8GB RAM — using Mid tier)"
        )
        tier = "mid"

    # Check if tier is valid
    if tier not in TIER_MAP:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return Response(
            request_id=request.request_id,
            tier_used=tier,
            corrections=[],
            latency_ms=elapsed_ms,
            error=f"invalid_tier: {tier}",
        )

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
        return Response(
            request_id=request.request_id,
            tier_used=tier,
            corrections=[],
            latency_ms=elapsed_ms,
            error=f"backend_error: {type(e).__name__}: {str(e)}",
        )
