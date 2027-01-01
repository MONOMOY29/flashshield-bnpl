import importlib
import sys
from pathlib import Path
from typing import Any

from app.schemas.analyze import DetectionOutput, MandateEventInput


def _ensure_repo_root_on_sys_path() -> None:
    """Allow importing sibling ``data_ml`` when backend runs from ``backend/``."""
    repo_root = Path(__file__).resolve().parents[3]
    if (repo_root / "data_ml" / "adapter.py").is_file():
        repo_root_str = str(repo_root)
        if repo_root_str not in sys.path:
            sys.path.insert(0, repo_root_str)


def _try_external_ml_engine(event_dict: dict[str, Any]) -> DetectionOutput | None:
    """Invoke ``data_ml.adapter.analyze_event(event_dict)`` when available.

    Falls back to ``_fallback_rules_engine`` only if ``data_ml`` or
    ``data_ml.adapter`` cannot be imported (or exposes no ``analyze_event``).
    Genuine errors inside the detector propagate rather than being masked.
    """
    _ensure_repo_root_on_sys_path()
    try:
        module = importlib.import_module("data_ml.adapter")
    except ModuleNotFoundError as exc:
        if exc.name in {"data_ml", "data_ml.adapter"}:
            return None
        raise

    analyze_fn = getattr(module, "analyze_event", None)
    if not callable(analyze_fn):
        return None

    raw = analyze_fn(event_dict)
    return DetectionOutput(**raw)


def _fallback_rules_engine(event: MandateEventInput) -> DetectionOutput:
    signals: list[str] = []
    counter_evidence: list[str] = []
    missing_data_flags: list[str] = []
    entity_graph_signals: list[str] = []
    linked_case_candidates: list[str] = []

    risk = 0.08
    confidence = 0.92
    restraint_applied = False

    # 1. Missing-data checks (surface uncertainty explicitly)
    if event.baseline_amount is None:
        missing_data_flags.append("missing_baseline_amount")
        confidence -= 0.18
    if not event.utr_number:
        missing_data_flags.append("missing_utr_number")
        confidence -= 0.08
    if not event.merchant_vpa:
        missing_data_flags.append("missing_merchant_vpa")
        confidence -= 0.06

    # 2. Amount-jump signal (e.g., Scenario B: 199 -> 799)
    if event.baseline_amount is not None:
        ratio = event.debit_amount / event.baseline_amount
        if ratio >= 2.5:
            signals.append(
                f"stealth_amount_jump:{event.baseline_amount:.0f}->{event.debit_amount:.0f}"
            )
            risk += 0.58
        elif ratio >= 1.5:
            signals.append(
                f"moderate_amount_increase:{event.baseline_amount:.0f}->{event.debit_amount:.0f}"
            )
            risk += 0.30
        else:
            counter_evidence.append("amount_matches_historical_baseline")

    # 3. Frequency / cadence shift & retry loops (Scenario C)
    if event.debits_last_24h >= 3:
        signals.append(f"cadence_burst:{event.debits_last_24h}_debits_in_24h")
        risk += 0.45
    if event.retry_count >= 3:
        signals.append(f"retry_loop_detected:{event.retry_count}_retries")
        risk += 0.25

    # 4. Payee metadata drift
    if event.payee_metadata_changed:
        signals.append("changed_payee_metadata")
        risk += 0.22

    # 5. Linked fraud ring indicators (Scenario D)
    if event.shared_payees:
        signals.append("shared_downstream_payee")
        entity_graph_signals.append(f"shared_payees:{','.join(event.shared_payees)}")
        linked_case_candidates.append("RING-CASE-SHARED-PAYEE")
        risk += 0.48
    if event.linked_urls:
        signals.append("shared_suspicious_url")
        entity_graph_signals.append(f"linked_urls:{','.join(event.linked_urls)}")
        linked_case_candidates.append("RING-CASE-SHARED-URL")
        risk += 0.25
    if event.related_mandates:
        entity_graph_signals.append(f"related_mandates:{','.join(event.related_mandates)}")
        risk += 0.15

    # 6. Benign counter-evidence & restraint (Scenario E: False Positive)
    if event.merchant_verified_benign:
        counter_evidence.append("verified_benign_merchant_registry_match")
        if signals:
            risk -= 0.38
            restraint_applied = True
    if event.prior_user_notice:
        counter_evidence.append("pre_debit_user_notification_recorded")
        if signals:
            risk -= 0.20
            restraint_applied = True
    if not event.shared_payees and not event.linked_urls:
        counter_evidence.append("no_linked_fraud_ring_identifiers")

    risk = round(max(0.02, min(0.99, risk)), 3)
    confidence = round(max(0.35, min(0.98, confidence)), 3)

    # Decision tiers
    if risk >= 0.70:
        decision = "high_priority_review"
        escalation_recommended = True
        explanation = (
            "High-risk recurring mandate anomaly detected. Human approval is required "
            "before opening a consent-scoped Recovery Ring case."
        )
    elif risk >= 0.35 or (restraint_applied and signals):
        decision = "review"
        escalation_recommended = not restraint_applied
        if restraint_applied:
            explanation = (
                "Anomaly triggered, but strong benign counter-evidence was found. "
                "Restraint applied; verify before escalating."
            )
        else:
            explanation = (
                "Moderate recurring-payment irregularity detected. Review signals "
                "and counter-evidence before deciding on escalation."
            )
    else:
        decision = "normal"
        escalation_recommended = False
        explanation = "Debit matches established recurring baseline with no alert signals."

    return DetectionOutput(
        engine="backend_fallback_rules_v1",
        risk_score=risk,
        confidence_score=confidence,
        decision=decision,
        restraint_applied=restraint_applied,
        escalation_recommended=escalation_recommended,
        signals=signals,
        counter_evidence=counter_evidence,
        missing_data_flags=missing_data_flags,
        entity_graph_signals=entity_graph_signals,
        linked_case_candidates=linked_case_candidates,
        explanation=explanation,
    )


def run_detection(event: MandateEventInput) -> DetectionOutput:
    external_result = _try_external_ml_engine(event.model_dump())
    if external_result is not None:
        return external_result
    return _fallback_rules_engine(event)
