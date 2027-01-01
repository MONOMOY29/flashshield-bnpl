"""Tests for deterministic event-local entity relationship graph analysis (M4)."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

from data_ml.detect import evaluate_mandate_rules, score_mandate_event
from data_ml.graph import MAX_GRAPH_RISK_CONTRIBUTION, analyze_entity_relationships
from data_ml.synthetic import generate_synthetic_dataset


def test_event_with_no_relationships() -> None:
    event = {
        "mandate_id": "MND-1001",
        "merchant_id": "MRC-STREAM-01",
        "merchant_name": "StreamBox India",
        "merchant_vpa": "streambox@okaxis",
        "debit_amount": 199.0,
        "baseline_amount": 199.0,
    }
    g = analyze_entity_relationships(event)
    assert g["entity_graph_signals"] == []
    assert g["linked_case_candidates"] == []
    assert g["graph_risk_contribution"] == 0.0
    assert g["strong_graph_evidence"] is False
    assert g["summary"]["node_count"] == 3  # mandate, merchant, vpa
    assert g["summary"]["edge_count"] == 2
    assert g["summary"]["component_count"] == 1


def test_single_shared_payee_linked_url_and_related_mandate() -> None:
    base = {
        "mandate_id": "MND-2001",
        "merchant_id": "MRC-2001",
        "merchant_name": "Test Merchant",
        "debit_amount": 300.0,
    }

    g_payee = analyze_entity_relationships({**base, "shared_payees": ["ring@syntheticupi"]})
    assert any("GRAPH_SHARED_PAYEE" in s for s in g_payee["entity_graph_signals"])
    assert g_payee["strong_graph_evidence"] is True
    assert len(g_payee["linked_case_candidates"]) == 1
    assert "unconfirmed_candidate" in g_payee["linked_case_candidates"][0]
    assert "RING-CASE" not in g_payee["linked_case_candidates"][0]

    g_url = analyze_entity_relationships({**base, "linked_urls": ["https://example.invalid/renew/"]})
    assert any("GRAPH_LINKED_URL" in s for s in g_url["entity_graph_signals"])
    assert g_url["strong_graph_evidence"] is False

    g_mnd = analyze_entity_relationships({**base, "related_mandates": ["mnd-9999"]})
    assert any("GRAPH_RELATED_MANDATE" in s for s in g_mnd["entity_graph_signals"])
    assert g_mnd["strong_graph_evidence"] is False
    assert "MND-9999" in g_mnd["linked_case_candidates"][0]


def test_multiple_relationship_types_duplicates_and_normalization() -> None:
    event = {
        "mandate_id": " mnd-5001 ",
        "merchant_id": " mrc-5001 ",
        "merchant_name": "Shell Merchant",
        "merchant_vpa": "RING-PAYEE@SyntheticUPI ",
        "debit_amount": 500.0,
        "shared_payees": ["  ring-payee@syntheticupi", "RING-PAYEE@SYNTHETICUPI"],
        "linked_urls": ["HTTPS://Renew-Fast.Example/path/", "https://renew-fast.example/path"],
        "related_mandates": ["mnd-5001", " mnd-8801 ", "MND-8801"],
    }
    g = analyze_entity_relationships(event)
    codes = {d["code"] for d in g["graph_signal_details"]}
    assert "GRAPH_SHARED_PAYEE" in codes
    assert "GRAPH_LINKED_URL" in codes
    assert "GRAPH_RELATED_MANDATE" in codes
    assert "GRAPH_MULTI_ENTITY_CONNECTION" in codes
    assert "GRAPH_IDENTIFIER_REUSE" in codes

    assert g["summary"]["shared_payee_count"] == 1
    assert g["summary"]["linked_url_count"] == 1
    assert g["summary"]["related_mandate_count"] == 1  # self-reference excluded
    assert g["summary"]["vpa_reused_as_shared_payee"] is True
    assert g["summary"]["duplicates_collapsed"] >= 3
    assert len(g["linked_case_candidates"]) == 3
    assert math.isfinite(g["graph_risk_contribution"])
    assert 0.0 < g["graph_risk_contribution"] <= MAX_GRAPH_RISK_CONTRIBUTION


def test_empty_missing_and_deterministic_graph_output() -> None:
    ev = {
        "mandate_id": "MND-EMPTY",
        "merchant_id": "MRC-EMPTY",
        "merchant_name": "Empty Rel",
        "debit_amount": 100.0,
        "shared_payees": ["", "   "],
        "linked_urls": [],
        "related_mandates": None,
    }
    g1 = analyze_entity_relationships(ev)
    g2 = analyze_entity_relationships(ev)
    assert g1 == g2
    assert g1["entity_graph_signals"] == []
    assert g1["linked_case_candidates"] == []
    assert g1["graph_risk_contribution"] == 0.0


def test_strong_graph_not_neutralized_by_benign_or_incomplete_baseline() -> None:
    # Benign flags + strong graph links must still remain visible and trigger high_priority_review
    ev_benign_plus_ring = {
        "mandate_id": "MND-RING-BENIGN",
        "merchant_id": "MRC-RING",
        "merchant_name": "Verified Shell",
        "merchant_vpa": "shell@syntheticupi",
        "debit_amount": 599.0,
        "baseline_amount": 199.0,
        "merchant_verified_benign": True,
        "prior_user_notice": True,
        "shared_payees": ["collect-ring-01@syntheticupi"],
        "linked_urls": ["https://renew-fast.example/mandate"],
        "utr_number": "UTR202701050599",
        "debit_timestamp": "2027-01-05T08:05:00Z",
    }
    res = score_mandate_event(ev_benign_plus_ring)
    assert res["decision"] == "high_priority_review"
    assert res["restraint_applied"] is False
    assert res["escalation_recommended"] is True
    assert len(res["entity_graph_signals"]) >= 3
    assert len(res["linked_case_candidates"]) >= 2

    # Incomplete baseline must not hide strong graph evidence
    ev_incomplete_plus_ring = {
        "mandate_id": "MND-INC-RING",
        "merchant_id": "MRC-INC-RING",
        "merchant_name": "Incomplete Shell",
        "debit_amount": 500.0,
        "baseline_amount": None,
        "recent_debits": [],
        "shared_payees": ["collect-ring-02@syntheticupi"],
        "linked_urls": ["https://verify-autopay.example/claim"],
    }
    inc_res = score_mandate_event(ev_incomplete_plus_ring)
    assert inc_res["decision"] == "high_priority_review"
    assert inc_res["restraint_applied"] is False
    assert inc_res["escalation_recommended"] is True
    assert "missing_baseline_amount" in inc_res["missing_data_flags"]
    assert len(inc_res["entity_graph_signals"]) >= 3
    assert len(inc_res["linked_case_candidates"]) == 2


def test_no_double_counting_and_backend_compatibility() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = repo_root / "backend"
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    pydantic = pytest.importorskip("pydantic")
    assert pydantic is not None
    from app.schemas.analyze import DetectionOutput

    for rec in generate_synthetic_dataset(seed=42, samples_per_category=5):
        evaluated = evaluate_mandate_rules(rec.event)
        entity_rule_signals = [
            s for s in evaluated["signal_details"] if s["category"] == "entity"
        ]
        # Only one consolidated ENTITY_GRAPH_RELATIONSHIP_RISK rule fires when graph risk > 0
        assert len(entity_rule_signals) <= 1
        model = DetectionOutput(**evaluated["detection"])
        assert 0.0 <= model.risk_score <= 1.0
