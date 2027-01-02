import importlib
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

VALID_ALERT_LEVELS = {"normal", "review", "high_review"}
VALID_DECISIONS = {"allow", "hold_for_approval", "recommend_decline"}
CRITICAL_BILL_CATEGORIES = frozenset({"electricity", "broadband", "sip", "emi"})


def _try_data_ml_detect(
    event: dict[str, Any],
    history: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Hook for Samir's data_ml/detect.py per contract.md Section 5."""
    repo_root = Path(__file__).resolve().parents[3]
    detect_file = repo_root / "data_ml" / "detect.py"
    if detect_file.exists() and str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    try:
        module = importlib.import_module("data_ml.detect")
    except ModuleNotFoundError:
        return None

    score_fn = getattr(module, "score_mandate_event", None)
    if not callable(score_fn):
        return None

    raw = score_fn(event, history)
    if not isinstance(raw, dict):
        return None
    return raw


def _parse_iso_raw(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


def _parse_iso_utc(ts: str | None) -> datetime | None:
    parsed = _parse_iso_raw(ts)
    if parsed is None:
        return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


def _compute_baseline(event: dict[str, Any], history: list[dict[str, Any]]) -> float | None:
    for key in ("agreed_amount_inr", "baseline_amount", "trial_amount_inr"):
        if event.get(key) is not None:
            return float(event[key])
    historical_amounts = [
        float(item["amount_inr"])
        for item in history
        if isinstance(item.get("amount_inr"), int | float) and float(item["amount_inr"]) > 0
    ]
    if not historical_amounts:
        return None
    return float(statistics.median(historical_amounts))


def _count_debits_last_24h(event: dict[str, Any], history: list[dict[str, Any]]) -> int:
    if event.get("debits_last_24h") is not None:
        return int(event["debits_last_24h"])
    current_dt = _parse_iso_utc(event.get("timestamp"))
    if current_dt is None:
        return 1
    count = 1
    for item in history:
        hist_dt = _parse_iso_utc(item.get("timestamp"))
        if hist_dt is not None and 0 <= (current_dt - hist_dt).total_seconds() <= 86400:
            count += 1
    return count


def _derive_decision(alert_level: str, restraint_applied: bool) -> str:
    if alert_level == "normal":
        return "allow"
    if alert_level == "high_review" and not restraint_applied:
        return "recommend_decline"
    return "hold_for_approval"


def _suggested_action_for(alert_level: str, decision: str, restraint_applied: bool) -> str:
    if decision == "recommend_decline":
        return (
            "Recommend declining authorization and preparing a human-approved "
            "Recovery Ring evidence packet"
        )
    if decision == "hold_for_approval" or alert_level == "review":
        if restraint_applied:
            return (
                "Restraint applied with counter-evidence; hold for quick human "
                "confirmation rather than declining"
            )
        return "Hold authorization and inspect mandate metadata before approving"
    return "Allow authorization; debit matches recurring mandate baseline"


def _apply_critical_bill_guardrail(
    event: dict[str, Any],
    result: dict[str, Any],
) -> dict[str, Any]:
    """Enforce contract.md PS 2 guardrail: critical bills never auto-decline on variance."""
    bill_category = str(event.get("bill_category") or "other").lower()
    if bill_category not in CRITICAL_BILL_CATEGORIES:
        return result

    has_ring_links = bool(event.get("shared_payees") or event.get("linked_urls"))
    if has_ring_links:
        return result

    guard_note = (
        f"Critical bill category ({bill_category}) protected against "
        "recommend_decline on amount variance"
    )
    counter_evidence = list(result.get("counter_evidence", []))
    if guard_note not in counter_evidence:
        counter_evidence.append(guard_note)

    alert_level = result["alert_level"]
    decision = result["decision"]
    restraint_applied = bool(result.get("restraint_applied", False))
    suggested_action = result["suggested_action"]

    if decision == "recommend_decline" or alert_level == "high_review":
        alert_level = "review"
        decision = "hold_for_approval"
        restraint_applied = True
        suggested_action = (
            f"Critical {bill_category} bill amount varied; hold for quick user "
            "confirmation instead of declining"
        )

    return {
        **result,
        "alert_level": alert_level,
        "decision": decision,
        "counter_evidence": counter_evidence,
        "restraint_applied": restraint_applied,
        "requires_human_approval": decision != "allow",
        "recovery_ring_eligible": False,
        "suggested_action": suggested_action,
    }


def _fallback_score_mandate_event(
    event: dict[str, Any],
    history: list[dict[str, Any]],
) -> dict[str, Any]:
    amount_inr = float(event["amount_inr"])
    trial_amount = (
        float(event["trial_amount_inr"])
        if event.get("trial_amount_inr") is not None
        else None
    )
    baseline = _compute_baseline(event, history)
    debits_24h = _count_debits_last_24h(event, history)
    retry_count = int(event.get("retry_count") or 0)
    retry_attempt = int(event.get("retry_attempt") or 1)
    shared_payees = list(event.get("shared_payees") or [])
    linked_urls = list(event.get("linked_urls") or [])
    related_mandates = list(event.get("related_mandates") or [])

    reason_codes: list[str] = []
    counter_evidence: list[str] = []
    entity_graph_signals: list[str] = []
    linked_case_candidates: list[str] = []

    risk = 0.08
    confidence = 0.92
    restraint_applied = False

    # 1. Silent post-trial jump OR baseline amount jump
    trial_jump_flagged = False
    if trial_amount is not None and amount_inr / trial_amount >= 2.5:
        pct_change = round(((amount_inr - trial_amount) / trial_amount) * 100)
        reason_codes.append(
            f"Silent post-trial price jump: INR {amount_inr:.0f} debit vs "
            f"INR {trial_amount:.0f} trial price (+{pct_change}%)"
        )
        risk += 0.72
        trial_jump_flagged = True

    if not trial_jump_flagged:
        if baseline is not None:
            pct_change = round(((amount_inr - baseline) / baseline) * 100)
            ratio = amount_inr / baseline
            if ratio >= 2.5:
                reason_codes.append(
                    f"Amount jump: INR {amount_inr:.0f} debit vs INR {baseline:.0f} "
                    f"historical mandate baseline (+{pct_change}%)"
                )
                risk += 0.68
            elif ratio >= 1.5:
                reason_codes.append(
                    f"Moderate amount increase: INR {amount_inr:.0f} vs "
                    f"INR {baseline:.0f} baseline (+{pct_change}%)"
                )
                risk += 0.30
            else:
                counter_evidence.append(
                    "Debit amount matches historical mandate baseline"
                )
        else:
            confidence -= 0.14
            counter_evidence.append(
                "No prior historical debits stored for this mandate yet"
            )
            if amount_inr >= 750:
                reason_codes.append(
                    f"High unbaselined recurring debit: INR {amount_inr:.0f} "
                    "with no prior baseline"
                )
                risk += 0.64
            elif amount_inr >= 400:
                reason_codes.append(
                    f"Elevated unbaselined recurring debit: INR {amount_inr:.0f}"
                )
                risk += 0.34
            else:
                counter_evidence.append(
                    "Debit within standard low-value recurring range"
                )

    # 2. Frequency shift & 3 AM post-salary retry loops (PS 2 + Scenario C)
    if debits_24h >= 3:
        reason_codes.append(
            f"Cadence spike: {debits_24h} debits recorded within 24 hours"
        )
        risk += 0.45

    raw_ts = _parse_iso_raw(event.get("timestamp"))
    utc_ts = _parse_iso_utc(event.get("timestamp"))
    salary_utc = _parse_iso_utc(event.get("last_salary_credit_at"))
    is_off_peak = raw_ts is not None and 0 <= raw_ts.hour < 5
    hours_since_salary: float | None = None
    if utc_ts is not None and salary_utc is not None:
        delta_h = (utc_ts - salary_utc).total_seconds() / 3600.0
        if 0 <= delta_h <= 12:
            hours_since_salary = delta_h

    effective_retries = max(retry_count, retry_attempt)
    if retry_attempt >= 3 and is_off_peak and hours_since_salary is not None and raw_ts:
        reason_codes.append(
            f"Off-peak post-salary retry loop: attempt #{retry_attempt} at "
            f"{raw_ts.hour:02d}:{raw_ts.minute:02d} "
            f"({hours_since_salary:.1f}h after salary credit)"
        )
        risk += 0.68
    elif retry_attempt >= 3 and is_off_peak and raw_ts:
        reason_codes.append(
            f"Off-peak retry loop: attempt #{retry_attempt} during late-night "
            f"hours ({raw_ts.hour:02d}:{raw_ts.minute:02d})"
        )
        risk += 0.50
    elif retry_count >= 3 or retry_attempt >= 3:
        reason_codes.append(
            f"Retry burst detected: {effective_retries} rapid retry attempts"
        )
        risk += 0.25

    # 3. Payee metadata drift
    if event.get("payee_metadata_changed"):
        reason_codes.append(
            "Payee metadata changed compared to registered mandate"
        )
        risk += 0.22

    # 4. Linked fraud-ring identifiers (Scenario D)
    if shared_payees:
        reason_codes.append(
            f"Shared downstream payee identifier linked to "
            f"{len(shared_payees)} ring entity(s)"
        )
        entity_graph_signals.append(f"shared_payees:{','.join(shared_payees)}")
        linked_case_candidates.append("RING-CASE-SHARED-PAYEE")
        risk += 0.48
    if linked_urls:
        reason_codes.append(
            "Merchant shares suspicious renewal URL across mandates"
        )
        entity_graph_signals.append(f"linked_urls:{','.join(linked_urls)}")
        linked_case_candidates.append("RING-CASE-SHARED-URL")
        risk += 0.25
    if related_mandates:
        entity_graph_signals.append(
            f"related_mandates:{','.join(related_mandates)}"
        )
        risk += 0.15

    # 5. Benign counter-evidence & restraint (Scenario E)
    if event.get("merchant_verified_benign"):
        counter_evidence.append(
            "Verified benign merchant active in allowlist registry"
        )
        if reason_codes:
            risk -= 0.38
            restraint_applied = True
    if event.get("prior_user_notice"):
        counter_evidence.append(
            "Pre-debit user notification recorded before amount change"
        )
        if reason_codes:
            risk -= 0.20
            restraint_applied = True
    if not shared_payees and not linked_urls:
        counter_evidence.append(
            "No shared downstream fraud-ring identifiers detected"
        )

    risk = round(max(0.02, min(0.99, risk)), 3)
    confidence = round(max(0.35, min(0.98, confidence)), 3)

    if risk >= 0.70:
        alert_level = "high_review"
    elif risk >= 0.35 or (restraint_applied and reason_codes):
        alert_level = "review"
    else:
        alert_level = "normal"

    decision = _derive_decision(alert_level, restraint_applied)
    requires_human_approval = decision != "allow"
    recovery_ring_eligible = alert_level == "high_review" and not restraint_applied

    result = {
        "engine": "backend_fallback_rules_v1",
        "alert_level": alert_level,
        "decision": decision,
        "risk_score": risk,
        "confidence": confidence,
        "reason_codes": reason_codes,
        "counter_evidence": counter_evidence,
        "suggested_action": _suggested_action_for(
            alert_level, decision, restraint_applied
        ),
        "requires_human_approval": requires_human_approval,
        "recovery_ring_eligible": recovery_ring_eligible,
        "restraint_applied": restraint_applied,
        "entity_graph_signals": entity_graph_signals,
        "linked_case_candidates": linked_case_candidates,
    }
    return _apply_critical_bill_guardrail(event, result)


def run_detection(
    event: dict[str, Any],
    history: list[dict[str, Any]],
) -> dict[str, Any]:
    external = _try_data_ml_detect(event, history)
    if external is not None:
        alert_level = str(external.get("alert_level", "review"))
        if alert_level not in VALID_ALERT_LEVELS:
            alert_level = "review"
        restraint_applied = bool(external.get("restraint_applied", False))
        raw_decision = str(external.get("decision", ""))
        decision = (
            raw_decision
            if raw_decision in VALID_DECISIONS
            else _derive_decision(alert_level, restraint_applied)
        )
        requires_human_approval = (
            False
            if decision == "allow"
            else bool(external.get("requires_human_approval", True))
        )
        result = {
            "engine": str(external.get("engine") or "data_ml_detect"),
            "alert_level": alert_level,
            "decision": decision,
            "risk_score": round(max(0.0, min(1.0, float(external["risk_score"]))), 3),
            "confidence": round(max(0.0, min(1.0, float(external["confidence"]))), 3),
            "reason_codes": list(external.get("reason_codes", [])),
            "counter_evidence": list(external.get("counter_evidence", [])),
            "suggested_action": str(
                external.get("suggested_action")
                or _suggested_action_for(alert_level, decision, restraint_applied)
            ),
            "requires_human_approval": requires_human_approval,
            "recovery_ring_eligible": bool(
                external.get("recovery_ring_eligible", alert_level == "high_review")
            ),
            "restraint_applied": restraint_applied,
            "entity_graph_signals": list(external.get("entity_graph_signals", [])),
            "linked_case_candidates": list(external.get("linked_case_candidates", [])),
        }
        return _apply_critical_bill_guardrail(event, result)

    return _fallback_score_mandate_event(event, history)