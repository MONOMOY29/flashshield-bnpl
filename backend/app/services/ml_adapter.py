import importlib
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

VALID_ALERT_LEVELS = {"normal", "review", "high_review"}


def _try_data_ml_detect(
    event: dict[str, Any],
    history: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Hook for Samir's data_ml/detect.py per contract.md Section 3."""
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


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        parsed = datetime.fromisoformat(ts)
        return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
    except ValueError:
        return None


def _compute_baseline(event: dict[str, Any], history: list[dict[str, Any]]) -> float | None:
    if event.get("baseline_amount") is not None:
        return float(event["baseline_amount"])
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
    current_dt = _parse_iso(event.get("timestamp"))
    if current_dt is None:
        return 1
    count = 1
    for item in history:
        hist_dt = _parse_iso(item.get("timestamp"))
        if hist_dt is not None and 0 <= (current_dt - hist_dt).total_seconds() <= 86400:
            count += 1
    return count


def _suggested_action_for(alert_level: str, restraint_applied: bool) -> str:
    if alert_level == "high_review":
        return "Review mandate and prepare human-approved Recovery Ring evidence packet"
    if alert_level == "review":
        if restraint_applied:
            return (
                "Benign counter-evidence detected; verify merchant notice before escalating"
            )
        return "Inspect cadence and debit metadata before deciding on human-approved escalation"
    return "No action required; debit matches recurring mandate baseline"


def _fallback_score_mandate_event(
    event: dict[str, Any],
    history: list[dict[str, Any]],
) -> dict[str, Any]:
    amount_inr = float(event["amount_inr"])
    baseline = _compute_baseline(event, history)
    debits_24h = _count_debits_last_24h(event, history)
    retry_count = int(event.get("retry_count") or 0)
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

    # 1. Amount jump vs baseline (or unbaselined heuristic)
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
                f"Moderate amount increase: INR {amount_inr:.0f} vs INR {baseline:.0f} "
                f"baseline (+{pct_change}%)"
            )
            risk += 0.30
        else:
            counter_evidence.append(
                "Debit amount matches historical mandate baseline")
    else:
        confidence -= 0.14
        counter_evidence.append(
            "No prior historical debits stored for this mandate yet")
        if amount_inr >= 750:
            reason_codes.append(
                f"High unbaselined recurring debit: INR {amount_inr:.0f} with no prior baseline"
            )
            risk += 0.64
        elif amount_inr >= 400:
            reason_codes.append(
                f"Elevated unbaselined recurring debit: INR {amount_inr:.0f}"
            )
            risk += 0.34
        else:
            counter_evidence.append(
                "Debit within standard low-value recurring range")

    # 2. Frequency shift & retry bursts (Scenario C)
    if debits_24h >= 3:
        reason_codes.append(
            f"Cadence spike: {debits_24h} debits recorded within 24 hours"
        )
        risk += 0.45
    if retry_count >= 3:
        reason_codes.append(
            f"Retry burst detected: {retry_count} rapid retry attempts")
        risk += 0.25

    # 3. Payee metadata drift
    if event.get("payee_metadata_changed"):
        reason_codes.append(
            "Payee metadata changed compared to registered mandate")
        risk += 0.22

    # 4. Linked fraud-ring identifiers (Scenario D)
    if shared_payees:
        reason_codes.append(
            f"Shared downstream payee identifier linked to {len(shared_payees)} ring entity(s)"
        )
        entity_graph_signals.append(f"shared_payees:{','.join(shared_payees)}")
        linked_case_candidates.append("RING-CASE-SHARED-PAYEE")
        risk += 0.48
    if linked_urls:
        reason_codes.append(
            "Merchant shares suspicious renewal URL across mandates")
        entity_graph_signals.append(f"linked_urls:{','.join(linked_urls)}")
        linked_case_candidates.append("RING-CASE-SHARED-URL")
        risk += 0.25
    if related_mandates:
        entity_graph_signals.append(
            f"related_mandates:{','.join(related_mandates)}")
        risk += 0.15

    # 5. Benign counter-evidence & restraint (Scenario E)
    if event.get("merchant_verified_benign"):
        counter_evidence.append(
            "Verified benign merchant active in allowlist registry")
        if reason_codes:
            risk -= 0.38
            restraint_applied = True
    if event.get("prior_user_notice"):
        counter_evidence.append(
            "Pre-debit user notification recorded before amount change")
        if reason_codes:
            risk -= 0.20
            restraint_applied = True
    if not shared_payees and not linked_urls:
        counter_evidence.append(
            "No shared downstream fraud-ring identifiers detected")

    risk = round(max(0.02, min(0.99, risk)), 3)
    confidence = round(max(0.35, min(0.98, confidence)), 3)

    if risk >= 0.70:
        alert_level = "high_review"
    elif risk >= 0.35 or (restraint_applied and reason_codes):
        alert_level = "review"
    else:
        alert_level = "normal"

    recovery_ring_eligible = alert_level == "high_review" and not restraint_applied

    return {
        "engine": "backend_fallback_rules_v1",
        "alert_level": alert_level,
        "risk_score": risk,
        "confidence": confidence,
        "reason_codes": reason_codes,
        "counter_evidence": counter_evidence,
        "suggested_action": _suggested_action_for(alert_level, restraint_applied),
        "requires_human_approval": True,
        "recovery_ring_eligible": recovery_ring_eligible,
        "restraint_applied": restraint_applied,
        "entity_graph_signals": entity_graph_signals,
        "linked_case_candidates": linked_case_candidates,
    }


def run_detection(
    event: dict[str, Any],
    history: list[dict[str, Any]],
) -> dict[str, Any]:
    external = _try_data_ml_detect(event, history)
    if external is not None:
        alert_level = str(external.get("alert_level", "review"))
        if alert_level not in VALID_ALERT_LEVELS:
            alert_level = "review"
        return {
            "engine": "data_ml_detect",
            "alert_level": alert_level,
            "risk_score": round(max(0.0, min(1.0, float(external["risk_score"]))), 3),
            "confidence": round(max(0.0, min(1.0, float(external["confidence"]))), 3),
            "reason_codes": list(external.get("reason_codes", [])),
            "counter_evidence": list(external.get("counter_evidence", [])),
            "suggested_action": str(
                external.get("suggested_action")
                or _suggested_action_for(alert_level, restraint_applied=False)
            ),
            "requires_human_approval": True,
            "recovery_ring_eligible": bool(
                external.get("recovery_ring_eligible",
                             alert_level == "high_review")
            ),
            "restraint_applied": bool(external.get("restraint_applied", False)),
            "entity_graph_signals": list(external.get("entity_graph_signals", [])),
            "linked_case_candidates": list(external.get("linked_case_candidates", [])),
        }

    return _fallback_score_mandate_event(event, history)
