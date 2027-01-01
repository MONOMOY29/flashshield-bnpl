from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.schemas.analyze import MandateEventInput
from app.schemas.consent import ConsentFlags, ConsentGateResult
from app.services.audit import append_audit_log

# Fields that must NEVER leave backend/, regardless of consent flags (prototype guardrails)
FORBIDDEN_GUARDRAIL_FIELDS = frozenset(
    {
        "upi_pin",
        "bank_account_number",
        "ifsc_code",
        "auto_block",
        "freeze_funds",
        "cancel_mandate",
    }
)

# Fields strictly gated by consent.trace (UTR check & FIFO trace)
TRACE_EVENT_FIELDS = (
    "utr_number",
    "debit_amount",
    "baseline_amount",
    "debit_timestamp",
    "recent_debits",
)

# Fields strictly gated by consent.link (Entity graph & linked fraud rings)
LINK_EVENT_FIELDS = (
    "shared_payees",
    "linked_urls",
    "related_mandates",
)
LINK_ANALYSIS_FIELDS = (
    "entity_graph_signals",
    "linked_case_candidates",
)


def _split_scopes(consent: ConsentFlags) -> tuple[list[str], list[str]]:
    scope_map = {
        "trace": consent.trace,
        "share": consent.share,
        "link": consent.link,
    }
    allowed = [name for name, enabled in scope_map.items() if enabled]
    denied = [name for name, enabled in scope_map.items() if not enabled]
    return allowed, denied


def scope_event_for_detection(
    event: MandateEventInput,
    consent: ConsentFlags,
) -> MandateEventInput:
    """Enforce individual trace/link consent scopes BEFORE invoking the detector.

    - ``link=False`` strips ``shared_payees``, ``linked_urls``, and ``related_mandates``.
    - ``trace=False`` strips ``utr_number`` and ``recent_debits``.
    """
    updates: dict[str, Any] = {}
    if not consent.link:
        updates["shared_payees"] = []
        updates["linked_urls"] = []
        updates["related_mandates"] = []
    if not consent.trace:
        updates["utr_number"] = None
        updates["recent_debits"] = []
    return event.model_copy(update=updates) if updates else event


def build_scoped_context(
    *,
    consent: ConsentFlags,
    raw_event: dict[str, Any],
    analysis_result: dict[str, Any],
) -> ConsentGateResult:
    allowed_scopes, denied_scopes = _split_scopes(consent)
    stripped_fields: list[str] = []

    # Record any forbidden guardrail fields present in input so they are visibly dropped
    for forbidden in sorted(FORBIDDEN_GUARDRAIL_FIELDS):
        if forbidden in raw_event or forbidden in analysis_result:
            stripped_fields.append(f"guardrail:{forbidden}")

    # Without explicit `share` consent, nothing may be shared externally
    if not consent.share:
        return ConsentGateResult(
            allowed_scopes=allowed_scopes,
            denied_scopes=denied_scopes,
            can_escalate=False,
            blocked_reason=(
                "Consent 'share' is required before sharing mandate or merchant "
                "context with Recovery Ring."
            ),
            stripped_fields=sorted(set(stripped_fields + ["all_external_context"])),
            scoped_payload={},
        )

    # Base mandate + merchant + explainability context (authorized by share=True)
    scoped_payload: dict[str, Any] = {
        "consent_scopes": allowed_scopes,
        "mandate_context": {
            "mandate_id": raw_event.get("mandate_id"),
            "cadence": raw_event.get("cadence"),
            "scenario_tag": raw_event.get("scenario_tag"),
        },
        "merchant_context": {
            "merchant_id": raw_event.get("merchant_id"),
            "merchant_name": raw_event.get("merchant_name"),
            "merchant_vpa": raw_event.get("merchant_vpa"),
            "merchant_category": raw_event.get("merchant_category"),
        },
        "detection_summary": {
            "engine": analysis_result.get("engine"),
            "risk_score": analysis_result.get("risk_score"),
            "confidence_score": analysis_result.get("confidence_score"),
            "decision": analysis_result.get("decision"),
            "restraint_applied": analysis_result.get("restraint_applied"),
            "escalation_recommended": analysis_result.get("escalation_recommended"),
            "signals": analysis_result.get("signals", []),
            "counter_evidence": analysis_result.get("counter_evidence", []),
            "missing_data_flags": analysis_result.get("missing_data_flags", []),
            "explanation": analysis_result.get("explanation"),
        },
        "guardrails": {
            "live_bank_api": False,
            "auto_debit_block": False,
            "live_fund_freeze": False,
            "human_approved": True,
        },
    }

    # Gate 2: trace (UTR verification & FIFO debit history)
    if consent.trace:
        scoped_payload["trace_context"] = {
            field: raw_event[field]
            for field in TRACE_EVENT_FIELDS
            if field in raw_event and raw_event[field] is not None
        }
    else:
        for field in TRACE_EVENT_FIELDS:
            if field in raw_event and raw_event[field] is not None:
                stripped_fields.append(f"trace:{field}")

    # Gate 3: link (Cross-case entity graph & shared payee indicators)
    if consent.link:
        link_context: dict[str, Any] = {
            field: raw_event[field]
            for field in LINK_EVENT_FIELDS
            if field in raw_event and raw_event[field] is not None
        }
        for field in LINK_ANALYSIS_FIELDS:
            if field in analysis_result and analysis_result[field] is not None:
                link_context[field] = analysis_result[field]
        scoped_payload["link_context"] = link_context
    else:
        for field in LINK_EVENT_FIELDS:
            if field in raw_event and raw_event[field] is not None:
                stripped_fields.append(f"link:{field}")
        for field in LINK_ANALYSIS_FIELDS:
            if field in analysis_result and analysis_result[field] is not None:
                stripped_fields.append(f"link:{field}")

    return ConsentGateResult(
        allowed_scopes=allowed_scopes,
        denied_scopes=denied_scopes,
        can_escalate=True,
        blocked_reason=None,
        stripped_fields=sorted(set(stripped_fields)),
        scoped_payload=scoped_payload,
    )


def enforce_escalation_consent(
    db: Session,
    *,
    consent: ConsentFlags,
    raw_event: dict[str, Any],
    analysis_result: dict[str, Any],
    actor_id: str,
    actor_role: str,
    analysis_id: str,
) -> ConsentGateResult:
    gate_result = build_scoped_context(
        consent=consent,
        raw_event=raw_event,
        analysis_result=analysis_result,
    )

    if not gate_result.can_escalate:
        append_audit_log(
            db,
            event_type="CONSENT_DENIED",
            actor_id=actor_id,
            actor_role=actor_role,
            resource_type="analysis_record",
            resource_id=analysis_id,
            details={
                "allowed_scopes": gate_result.allowed_scopes,
                "denied_scopes": gate_result.denied_scopes,
                "reason": gate_result.blocked_reason,
            },
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=gate_result.blocked_reason,
        )

    append_audit_log(
        db,
        event_type="CONSENT_ENFORCED",
        actor_id=actor_id,
        actor_role=actor_role,
        resource_type="analysis_record",
        resource_id=analysis_id,
        details={
            "allowed_scopes": gate_result.allowed_scopes,
            "denied_scopes": gate_result.denied_scopes,
            "stripped_fields": gate_result.stripped_fields,
        },
    )
    return gate_result
