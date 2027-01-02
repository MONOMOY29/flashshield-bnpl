import uuid
from datetime import UTC, datetime
from typing import Any

import httpx

from app.core.config import settings
from app.schemas.escalation import RecoveryRingResult

GUARDRAIL_NOTICE = (
    "Advisory investigation packet only: no live bank/NPCI calls, "
    "no automatic debit blocking, no live fund freezes, and no guaranteed fund recovery."
)


def _run_utr_check(scoped_payload: dict[str, Any]) -> dict[str, Any]:
    trace_ctx = scoped_payload.get("trace_context")
    if trace_ctx is None:
        return {
            "status": "skipped_no_trace_consent",
            "passed": None,
            "utr_number": None,
        }

    utr = trace_ctx.get("utr_number")
    if not utr:
        return {
            "status": "missing_utr",
            "passed": False,
            "utr_number": None,
        }

    is_valid_format = isinstance(utr, str) and len(utr) >= 10 and utr.isalnum()
    return {
        "status": "verified_format" if is_valid_format else "invalid_format",
        "passed": is_valid_format,
        "utr_number": utr,
    }


def _run_fifo_trace(scoped_payload: dict[str, Any]) -> dict[str, Any]:
    trace_ctx = scoped_payload.get("trace_context")
    if trace_ctx is None:
        return {
            "status": "skipped_no_trace_consent",
            "traced_amount": None,
            "hops": [],
        }

    debit_amount = trace_ctx.get("amount_inr")
    merchant_vpa = (
        scoped_payload.get("merchant_context", {}).get("merchant_vpa")
        or scoped_payload.get("merchant_context", {}).get("merchant_id")
        or "unknown@upi"
    )
    timestamp = trace_ctx.get("timestamp") or datetime.now(UTC).isoformat()


    hops: list[dict[str, Any]] = [
        {
            "hop": 1,
            "direction": "mandate_debit",
            "destination": merchant_vpa,
            "amount": debit_amount,
            "timestamp": timestamp,
        }
    ]

    link_ctx = scoped_payload.get("link_context") or {}
    for idx, payee in enumerate(link_ctx.get("shared_payees", []), start=2):
        hops.append(
            {
                "hop": idx,
                "direction": "linked_downstream_payee",
                "destination": payee,
                "amount": debit_amount,
                "timestamp": timestamp,
            }
        )

    return {
        "status": "completed",
        "traced_amount": debit_amount,
        "hop_count": len(hops),
        "hops": hops,
    }


def _compute_recoverability_rank(
    utr_check: dict[str, Any],
    scoped_payload: dict[str, Any],
) -> str:
    if utr_check["passed"] is None:
        return "undetermined"
    if not utr_check["passed"]:
        return "low"

    link_ctx = scoped_payload.get("link_context") or {}
    has_downstream_ring = bool(link_ctx.get("shared_payees"))
    if has_downstream_ring:
        return "medium"
    return "high"


def dispatch_to_recovery_ring(
    *,
    scoped_payload: dict[str, Any],
    analysis_id: str,
    intake_language: str,
    reviewer_note: str | None,
) -> RecoveryRingResult:
    case_ref = f"RR-{uuid.uuid4().hex[:10].upper()}"

    if settings.recovery_ring_url:
        try:
            response = httpx.post(
                settings.recovery_ring_url,
                json={
                    "case_ref": case_ref,
                    "analysis_id": analysis_id,
                    "intake_language": intake_language,
                    "reviewer_note": reviewer_note,
                    "scoped_payload": scoped_payload,
                },
                timeout=settings.recovery_ring_timeout_seconds,
            )
            response.raise_for_status()
            remote = response.json()
            return RecoveryRingResult(
                bridge_mode="external_recovery_ring_http",
                recovery_case_ref=remote.get("recovery_case_ref", case_ref),
                intake_language=intake_language,
                utr_check=remote.get("utr_check", {}),
                fifo_trace=remote.get("fifo_trace", {}),
                recoverability_rank=remote.get("recoverability_rank", "undetermined"),
                evidence_packet=remote.get("evidence_packet", scoped_payload),
                guardrail_notice=GUARDRAIL_NOTICE,
            )
        except httpx.HTTPError:
            # Fall back to deterministic local bridge so live demos never break
            pass

    utr_check = _run_utr_check(scoped_payload)
    fifo_trace = _run_fifo_trace(scoped_payload)
    recoverability_rank = _compute_recoverability_rank(utr_check, scoped_payload)

    evidence_packet = {
        "case_ref": case_ref,
        "analysis_id": analysis_id,
        "generated_at": datetime.now(UTC).isoformat(),
        "intake_language": intake_language,
        "reviewer_note": reviewer_note,
        "consent_scopes": scoped_payload.get("consent_scopes", []),
        "mandate_context": scoped_payload.get("mandate_context", {}),
        "merchant_context": scoped_payload.get("merchant_context", {}),
        "detection_summary": scoped_payload.get("detection_summary", {}),
        "utr_check": utr_check,
        "fifo_trace": fifo_trace,
        "link_context": scoped_payload.get("link_context"),
        "guardrails": scoped_payload.get("guardrails", {}),
    }

    return RecoveryRingResult(
        bridge_mode="local_recovery_ring_bridge_v1",
        recovery_case_ref=case_ref,
        intake_language=intake_language,
        utr_check=utr_check,
        fifo_trace=fifo_trace,
        recoverability_rank=recoverability_rank,
        evidence_packet=evidence_packet,
        guardrail_notice=GUARDRAIL_NOTICE,
    )
