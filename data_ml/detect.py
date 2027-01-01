"""Deterministic, explainable rules-based anomaly detector for UPI recurring mandates (M3+M4).

Consumes the M2 feature contract (``extract_features``) and M4 entity-relationship
analysis (``analyze_entity_relationships``) for a single self-contained mandate
event and returns a structured result compatible with
``backend.app.schemas.analyze.DetectionOutput``.

This is a rules-based prototype detector for synthetic and user-imported records.
It never accesses dataset ground-truth labels and does not use ML models.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

from data_ml.features import LEAKAGE_KEYS, extract_features
from data_ml.graph import analyze_entity_relationships

ENGINE_NAME = "data_ml_rules_graph_v1"

HIGH_PRIORITY_THRESHOLD = 0.70
REVIEW_THRESHOLD = 0.35
ESCALATION_THRESHOLD = 0.45

BASE_RISK = 0.05
BASE_CONFIDENCE = 0.95


@dataclass(frozen=True)
class RuleSignal:
    """Structured explanation for a single triggered rule or counter-evidence item."""

    code: str
    category: str
    severity: str
    contribution: float
    observed_value: str
    explanation: str

    def format_text(self) -> str:
        sign = "+" if self.contribution >= 0 else ""
        return (
            f"{self.code} | category={self.category} | severity={self.severity} | "
            f"contribution={sign}{self.contribution:.2f} | observed={self.observed_value} | "
            f"{self.explanation}"
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _clamp(value: float, low: float, high: float) -> float:
    if not math.isfinite(value):
        return low
    return round(max(low, min(high, value)), 3)


def evaluate_mandate_rules(event: dict[str, Any]) -> dict[str, Any]:
    """Evaluate explainable rules, entity-graph signals, counter-evidence, and restraint.

    Entity-relationship risk is scored once via ``analyze_entity_relationships(event)``
    to avoid double-counting raw identifier counts alongside graph signals.
    """
    if not isinstance(event, dict):
        raise TypeError("event must be a dictionary")
    if isinstance(event.get("event"), dict) and any(k in event for k in LEAKAGE_KEYS):
        raise ValueError("score_mandate_event expects the inner event dict, not the dataset wrapper")

    features = extract_features(event)
    graph = analyze_entity_relationships(event)

    signals: list[RuleSignal] = []
    counter_evidence: list[RuleSignal] = []
    missing_data_flags: list[str] = []

    raw_risk = BASE_RISK
    confidence = BASE_CONFIDENCE

    # ------------------------------------------------------------------
    # 1. Data quality & confidence (missing data lowers confidence, not risk)
    # ------------------------------------------------------------------
    if features["missing_baseline_amount"]:
        missing_data_flags.append("missing_baseline_amount")
        confidence -= 0.22
    elif features["zero_or_invalid_baseline_amount"]:
        missing_data_flags.append("zero_or_invalid_baseline_amount")
        confidence -= 0.22

    if features["insufficient_history"]:
        missing_data_flags.append("insufficient_history")
        confidence -= 0.15

    if features["missing_utr_number"]:
        missing_data_flags.append("missing_utr_number")
        confidence -= 0.10

    if features["missing_merchant_vpa"]:
        missing_data_flags.append("missing_merchant_vpa")
        confidence -= 0.08

    if features["missing_debit_timestamp"]:
        missing_data_flags.append("missing_debit_timestamp")
        confidence -= 0.05

    if features["effective_baseline_source"] == "history_median":
        missing_data_flags.append("baseline_inferred_from_history")
        confidence -= 0.06

    # ------------------------------------------------------------------
    # 2. Amount anomaly rules (mutually exclusive to avoid double counting)
    # ------------------------------------------------------------------
    ratio = features["amount_to_baseline_ratio"]
    eff_base = features["effective_baseline_amount"]
    debit = features["debit_amount"]
    zscore = features["history_zscore"]

    if ratio is not None and eff_base is not None:
        if ratio >= 2.5:
            contrib = 0.50
            raw_risk += contrib
            signals.append(
                RuleSignal(
                    code="AMOUNT_SPIKE_HIGH",
                    category="amount",
                    severity="high",
                    contribution=contrib,
                    observed_value=f"ratio={ratio:.2f}x (debit={debit:.2f}, baseline={eff_base:.2f})",
                    explanation="Current debit is at least 2.5x the effective recurring baseline.",
                )
            )
        elif ratio >= 1.5:
            contrib = 0.28
            raw_risk += contrib
            signals.append(
                RuleSignal(
                    code="AMOUNT_INCREASE_MODERATE",
                    category="amount",
                    severity="medium",
                    contribution=contrib,
                    observed_value=f"ratio={ratio:.2f}x (debit={debit:.2f}, baseline={eff_base:.2f})",
                    explanation="Current debit increased by 50% or more over the effective baseline.",
                )
            )
        elif zscore is not None and zscore >= 3.0:
            contrib = 0.22
            raw_risk += contrib
            signals.append(
                RuleSignal(
                    code="HISTORY_ZSCORE_ANOMALY",
                    category="amount",
                    severity="medium",
                    contribution=contrib,
                    observed_value=f"zscore={zscore:.2f} (debit={debit:.2f})",
                    explanation="Current debit deviates significantly from historical spread.",
                )
            )
    elif zscore is not None and zscore >= 3.0:
        contrib = 0.22
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="HISTORY_ZSCORE_ANOMALY",
                category="amount",
                severity="medium",
                contribution=contrib,
                observed_value=f"zscore={zscore:.2f} (debit={debit:.2f})",
                explanation="Current debit deviates significantly from historical spread.",
            )
        )

    # ------------------------------------------------------------------
    # 3. Cadence & frequency rules (non-overlapping tiers)
    # ------------------------------------------------------------------
    debits_24h = features["debits_last_24h"]
    interval_ratio = features["cadence_interval_ratio"]

    if debits_24h >= 3:
        contrib = 0.42
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="CADENCE_BURST_24H",
                category="cadence",
                severity="high",
                contribution=contrib,
                observed_value=f"debits_last_24h={debits_24h}",
                explanation="Three or more debits occurred within a 24-hour window.",
            )
        )
    elif interval_ratio is not None and interval_ratio < 0.25:
        contrib = 0.28
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="CADENCE_INTERVAL_COMPRESSION",
                category="cadence",
                severity="medium",
                contribution=contrib,
                observed_value=f"cadence_interval_ratio={interval_ratio:.3f}",
                explanation="Observed interval between debits is under 25% of expected cadence.",
            )
        )
    elif debits_24h == 2:
        contrib = 0.18
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="CADENCE_MULTI_DEBIT_24H",
                category="cadence",
                severity="medium",
                contribution=contrib,
                observed_value=f"debits_last_24h={debits_24h}",
                explanation="Multiple debits occurred within 24 hours on a recurring mandate.",
            )
        )

    # ------------------------------------------------------------------
    # 4. Retry & off-peak pattern rules
    # ------------------------------------------------------------------
    retries = features["retry_count"]
    hist_retries = features["history_retried_count"]

    if retries >= 4 or hist_retries >= 3:
        contrib = 0.30
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="RETRY_BURST_HIGH",
                category="retry",
                severity="high",
                contribution=contrib,
                observed_value=f"retry_count={retries}, history_retried_count={hist_retries}",
                explanation="High volume of automated debit retries observed.",
            )
        )
    elif retries == 3 or hist_retries == 2:
        contrib = 0.22
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="RETRY_BURST_MODERATE",
                category="retry",
                severity="medium",
                contribution=contrib,
                observed_value=f"retry_count={retries}, history_retried_count={hist_retries}",
                explanation="Repeated debit retry pattern observed.",
            )
        )

    if features["is_off_peak_hour_utc"] is True and (retries >= 2 or features["is_cadence_burst"]):
        contrib = 0.08
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="OFF_PEAK_AUTOMATION_BURST",
                category="cadence",
                severity="low",
                contribution=contrib,
                observed_value="off_peak_utc=True",
                explanation="Burst or repeated retries occurred during 00:00–04:59 UTC.",
            )
        )

    # ------------------------------------------------------------------
    # 5. Merchant metadata & M4 entity-relationship integration (no double-counting)
    # ------------------------------------------------------------------
    if features["payee_metadata_changed"]:
        contrib = 0.20
        raw_risk += contrib
        signals.append(
            RuleSignal(
                code="PAYEE_METADATA_CHANGED",
                category="merchant",
                severity="medium",
                contribution=contrib,
                observed_value="payee_metadata_changed=True",
                explanation="Payee display or VPA metadata changed prior to this debit.",
            )
        )

    graph_contrib = float(graph["graph_risk_contribution"])
    entity_graph_signals: list[str] = list(graph["entity_graph_signals"])
    linked_case_candidates: list[str] = list(graph["linked_case_candidates"])
    strong_graph_evidence = bool(graph["strong_graph_evidence"])
    has_graph_signals = len(entity_graph_signals) > 0

    if graph_contrib > 0.0:
        raw_risk += graph_contrib
        signals.append(
            RuleSignal(
                code="ENTITY_GRAPH_RELATIONSHIP_RISK",
                category="entity",
                severity="high" if strong_graph_evidence else "medium",
                contribution=graph_contrib,
                observed_value=(
                    f"payees={graph['summary']['shared_payee_count']}, "
                    f"urls={graph['summary']['linked_url_count']}, "
                    f"mandates={graph['summary']['related_mandate_count']}"
                ),
                explanation="Event-local entity graph identified connected relationship indicators.",
            )
        )

    # ------------------------------------------------------------------
    # 6. Counter-evidence rules (evaluated independently)
    # ------------------------------------------------------------------
    if ratio is not None and 0.85 <= ratio <= 1.15:
        counter_evidence.append(
            RuleSignal(
                code="AMOUNT_CONSISTENT_WITH_BASELINE",
                category="counter_evidence",
                severity="info",
                contribution=0.0,
                observed_value=f"ratio={ratio:.2f}x",
                explanation="Current debit remains within 15% of the effective baseline.",
            )
        )

    if debits_24h <= 1 and (interval_ratio is None or interval_ratio >= 0.75):
        counter_evidence.append(
            RuleSignal(
                code="CADENCE_CONSISTENT",
                category="counter_evidence",
                severity="info",
                contribution=0.0,
                observed_value=f"debits_last_24h={debits_24h}",
                explanation="Debit frequency aligns with declared recurring schedule.",
            )
        )

    if retries == 0 and hist_retries == 0:
        counter_evidence.append(
            RuleSignal(
                code="NO_RETRY_BURST",
                category="counter_evidence",
                severity="info",
                contribution=0.0,
                observed_value="retry_count=0",
                explanation="No automated retry bursts recorded.",
            )
        )

    if not features["payee_metadata_changed"]:
        counter_evidence.append(
            RuleSignal(
                code="PAYEE_METADATA_CONSISTENT",
                category="counter_evidence",
                severity="info",
                contribution=0.0,
                observed_value="payee_metadata_changed=False",
                explanation="Merchant/payee metadata is unchanged.",
            )
        )

    if not has_graph_signals:
        counter_evidence.append(
            RuleSignal(
                code="NO_ENTITY_LINKS",
                category="counter_evidence",
                severity="info",
                contribution=0.0,
                observed_value="total_entity_link_count=0",
                explanation="No shared downstream payees, suspicious URLs, or linked mandates found.",
            )
        )

    if (
        features["recent_debit_count"] >= 2
        and features["history_failed_count"] == 0
        and hist_retries == 0
        and ratio is not None
        and ratio <= 1.25
    ):
        counter_evidence.append(
            RuleSignal(
                code="HISTORY_SUPPORTS_NORMAL",
                category="counter_evidence",
                severity="info",
                contribution=0.0,
                observed_value=f"recent_debit_count={features['recent_debit_count']}",
                explanation="Recent transaction history is clean and consistent with current debit.",
            )
        )

    has_benign_registry = bool(features["merchant_verified_benign"])
    has_prior_notice = bool(features["prior_user_notice"])

    # Critical restraint safeguard: generic benign indicators cannot neutralize strong graph evidence
    if has_benign_registry:
        if strong_graph_evidence:
            mitigation = 0.0
            note = " (mitigation blocked: strong entity-graph relationship evidence present)"
        elif has_graph_signals:
            mitigation = -0.10 if signals else 0.0
            note = " (partial mitigation only due to weak entity relationship signal)"
        else:
            mitigation = -0.25 if signals else 0.0
            note = ""
        raw_risk += mitigation
        counter_evidence.append(
            RuleSignal(
                code="MERCHANT_VERIFIED_BENIGN",
                category="counter_evidence",
                severity="info",
                contribution=mitigation,
                observed_value="merchant_verified_benign=True",
                explanation=f"Merchant is present in the verified benign registry.{note}",
            )
        )

    if has_prior_notice:
        if strong_graph_evidence:
            mitigation = 0.0
            note = " (mitigation blocked: strong entity-graph relationship evidence present)"
        elif has_graph_signals:
            mitigation = -0.05 if signals else 0.0
            note = " (partial mitigation only due to weak entity relationship signal)"
        else:
            mitigation = -0.15 if signals else 0.0
            note = ""
        raw_risk += mitigation
        counter_evidence.append(
            RuleSignal(
                code="PRIOR_USER_NOTICE_RECORDED",
                category="counter_evidence",
                severity="info",
                contribution=mitigation,
                observed_value="prior_user_notice=True",
                explanation=f"Pre-debit user notification was recorded prior to debit.{note}",
            )
        )

    # ------------------------------------------------------------------
    # 7. Restraint safeguard, risk clamping, and decision tiering
    # ------------------------------------------------------------------
    risk_score = _clamp(raw_risk, 0.02, 0.99)
    confidence_score = _clamp(confidence, 0.25, 0.98)

    benign_restraint_active = bool(
        signals
        and (has_benign_registry or has_prior_notice)
        and not strong_graph_evidence
        and not has_graph_signals
    )
    incomplete_baseline_restraint = bool(
        (
            features["missing_baseline_amount"]
            or features["zero_or_invalid_baseline_amount"]
            or features["insufficient_history"]
        )
        and not strong_graph_evidence
        and not has_graph_signals
        and risk_score < HIGH_PRIORITY_THRESHOLD
        and features["missing_metadata_count"] >= 2
    )

    restraint_applied = benign_restraint_active or incomplete_baseline_restraint

    if risk_score >= HIGH_PRIORITY_THRESHOLD and not benign_restraint_active:
        decision = "high_priority_review"
        escalation_recommended = True
        if strong_graph_evidence and (has_benign_registry or has_prior_notice):
            explanation = (
                "High-risk recurring mandate anomaly with strong entity-relationship evidence. "
                "Generic benign counter-evidence did not suppress escalation; human approval required."
            )
        else:
            explanation = (
                "High-risk recurring mandate anomaly detected across behavioral and/or entity-graph "
                "signals. Human review and explicit approval are required before escalation."
            )
    elif risk_score >= REVIEW_THRESHOLD or restraint_applied:
        decision = "review"
        if benign_restraint_active:
            escalation_recommended = False
            explanation = (
                "Anomalous signal observed, but strong benign counter-evidence triggered restraint "
                "with no entity-graph links. Human review recommended instead of escalation."
            )
        elif incomplete_baseline_restraint:
            escalation_recommended = False
            explanation = (
                "Insufficient baseline or transaction metadata reduces confidence; flagged for "
                "lightweight human verification without treating missing data as fraud."
            )
        else:
            escalation_recommended = risk_score >= ESCALATION_THRESHOLD or strong_graph_evidence
            explanation = (
                "Moderate recurring-mandate or relationship irregularity detected. Review signals, "
                "entity graph evidence, confidence, and counter-evidence before escalation."
            )
    else:
        decision = "normal"
        escalation_recommended = False
        explanation = "Debit aligns with established recurring baseline and shows no alert signals."

    detection_output = {
        "engine": ENGINE_NAME,
        "risk_score": risk_score,
        "confidence_score": confidence_score,
        "decision": decision,
        "restraint_applied": restraint_applied,
        "escalation_recommended": escalation_recommended,
        "signals": [s.format_text() for s in signals],
        "counter_evidence": [c.format_text() for c in counter_evidence],
        "missing_data_flags": missing_data_flags,
        "entity_graph_signals": entity_graph_signals,
        "linked_case_candidates": linked_case_candidates,
        "explanation": explanation,
    }

    return {
        "detection": detection_output,
        "signal_details": [s.to_dict() for s in signals],
        "counter_evidence_details": [c.to_dict() for c in counter_evidence],
        "graph": graph,
    }


def score_mandate_event(event: dict[str, Any]) -> dict[str, Any]:
    """Score a single self-contained mandate event and return DetectionOutput-compatible fields."""
    return evaluate_mandate_rules(event)["detection"]
