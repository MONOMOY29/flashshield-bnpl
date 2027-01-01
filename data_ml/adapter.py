"""Compatibility adapter bridging ``data_ml.detect`` to ``backend`` (M6).

Exposes ``analyze_event(event_dict)`` expected by
``backend.app.services.ml_adapter._try_external_ml_engine``.
All detection, graph, counter-evidence, and restraint logic lives in
``data_ml.detect.score_mandate_event``; this adapter translates and validates
the dictionary shape without duplicating rules or triggering financial actions.
"""

from __future__ import annotations

from typing import Any

from data_ml.detect import score_mandate_event

VALID_DECISIONS: frozenset[str] = frozenset({"normal", "review", "high_priority_review"})


def analyze_event(event_dict: dict[str, Any]) -> dict[str, Any]:
    """Run ``score_mandate_event`` on a backend event dict and return DetectionOutput fields.

    Limitation: ``backend.app.schemas.analyze.DetectionOutput`` represents
    ``signals``, ``counter_evidence``, ``entity_graph_signals``, and
    ``linked_case_candidates`` as ``list[str]``, so structured per-rule metadata
    (category, severity, contribution, observed value) is encoded into the
    standardized pipe-delimited string format produced by ``score_mandate_event``.
    """
    if not isinstance(event_dict, dict):
        raise TypeError("event_dict must be a dictionary")

    result = score_mandate_event(dict(event_dict))
    decision = str(result.get("decision", ""))
    if decision not in VALID_DECISIONS:
        raise ValueError(f"Unsupported detector decision: {decision!r}")

    return {
        "engine": str(result["engine"]),
        "risk_score": float(result["risk_score"]),
        "confidence_score": float(result["confidence_score"]),
        "decision": decision,
        "restraint_applied": bool(result["restraint_applied"]),
        "escalation_recommended": bool(result["escalation_recommended"]),
        "signals": [str(item) for item in result.get("signals", [])],
        "counter_evidence": [str(item) for item in result.get("counter_evidence", [])],
        "missing_data_flags": [str(item) for item in result.get("missing_data_flags", [])],
        "entity_graph_signals": [str(item) for item in result.get("entity_graph_signals", [])],
        "linked_case_candidates": [str(item) for item in result.get("linked_case_candidates", [])],
        "explanation": str(result["explanation"]),
    }
