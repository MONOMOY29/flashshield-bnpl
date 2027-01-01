"""Tests for explainable rules-based mandate anomaly detection (M3)."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import pytest

from data_ml.detect import (
    ENGINE_NAME,
    HIGH_PRIORITY_THRESHOLD,
    REVIEW_THRESHOLD,
    evaluate_mandate_rules,
    score_mandate_event,
)
from data_ml.synthetic import generate_synthetic_dataset


def _assert_valid_output(res: dict[str, Any]) -> None:
    expected_keys = {
        "engine",
        "risk_score",
        "confidence_score",
        "decision",
        "restraint_applied",
        "escalation_recommended",
        "signals",
        "counter_evidence",
        "missing_data_flags",
        "entity_graph_signals",
        "linked_case_candidates",
        "explanation",
    }
    assert set(res.keys()) == expected_keys
    assert res["engine"] == ENGINE_NAME
    assert isinstance(res["risk_score"], float) and math.isfinite(res["risk_score"])
    assert 0.0 <= res["risk_score"] <= 1.0
    assert isinstance(res["confidence_score"], float) and math.isfinite(res["confidence_score"])
    assert 0.0 <= res["confidence_score"] <= 1.0
    assert res["decision"] in {"normal", "review", "high_priority_review"}
    assert isinstance(res["restraint_applied"], bool)
    assert isinstance(res["escalation_recommended"], bool)
    assert isinstance(res["entity_graph_signals"], list)
    assert isinstance(res["linked_case_candidates"], list)
    assert isinstance(res["explanation"], str) and len(res["explanation"]) > 10


def test_normal_recurring_event() -> None:
    event = {
        "mandate_id": "MND-1001",
        "merchant_id": "MRC-STREAM-01",
        "merchant_name": "StreamBox India",
        "merchant_vpa": "streambox@okaxis",
        "debit_amount": 199.0,
        "baseline_amount": 199.0,
        "cadence": "monthly",
        "debits_last_24h": 1,
        "retry_count": 0,
        "utr_number": "UTR202701010001",
        "debit_timestamp": "2027-01-01T09:00:00Z",
        "recent_debits": [
            {"debit_timestamp": "2026-11-01T09:00:00Z", "debit_amount": 199.0, "status": "settled"},
            {"debit_timestamp": "2026-12-01T09:00:00Z", "debit_amount": 199.0, "status": "settled"},
        ],
    }
    res = score_mandate_event(event)
    _assert_valid_output(res)
    assert res["decision"] == "normal"
    assert res["risk_score"] < REVIEW_THRESHOLD
    assert res["confidence_score"] >= 0.90
    assert res["restraint_applied"] is False
    assert res["escalation_recommended"] is False
    assert res["signals"] == []
    assert any("AMOUNT_CONSISTENT_WITH_BASELINE" in c for c in res["counter_evidence"])


def test_unexpected_amount_jump() -> None:
    event = {
        "mandate_id": "MND-1002",
        "merchant_id": "MRC-TRIAL-99",
        "merchant_name": "QuickFit Pro Trial",
        "merchant_vpa": "quickfit@ybl",
        "debit_amount": 799.0,
        "baseline_amount": 199.0,
        "cadence": "monthly",
        "debits_last_24h": 1,
        "retry_count": 0,
        "payee_metadata_changed": True,
        "utr_number": "UTR202701020799",
        "debit_timestamp": "2027-01-02T11:15:00Z",
        "recent_debits": [
            {"debit_timestamp": "2026-11-02T11:15:00Z", "debit_amount": 199.0, "status": "settled"},
            {"debit_timestamp": "2026-12-02T11:15:00Z", "debit_amount": 199.0, "status": "settled"},
        ],
    }
    res = score_mandate_event(event)
    _assert_valid_output(res)
    assert res["decision"] == "high_priority_review"
    assert res["risk_score"] >= HIGH_PRIORITY_THRESHOLD
    assert res["escalation_recommended"] is True
    assert any("AMOUNT_SPIKE_HIGH" in s for s in res["signals"])
    assert any("PAYEE_METADATA_CHANGED" in s for s in res["signals"])


def test_cadence_shift_and_retry_burst() -> None:
    event = {
        "mandate_id": "MND-1003",
        "merchant_id": "MRC-CLOUD-42",
        "merchant_name": "CloudVault Backup",
        "merchant_vpa": "cloudvault@okicici",
        "debit_amount": 249.0,
        "baseline_amount": 249.0,
        "cadence": "monthly",
        "debits_last_24h": 4,
        "retry_count": 4,
        "utr_number": "UTR202701030249",
        "debit_timestamp": "2027-01-03T03:40:00Z",
        "recent_debits": [
            {"debit_timestamp": "2027-01-02T22:00:00Z", "debit_amount": 249.0, "status": "retried"},
            {"debit_timestamp": "2027-01-03T01:00:00Z", "debit_amount": 249.0, "status": "retried"},
        ],
    }
    res = score_mandate_event(event)
    _assert_valid_output(res)
    assert res["decision"] == "high_priority_review"
    assert res["escalation_recommended"] is True
    assert any("CADENCE_BURST_24H" in s for s in res["signals"])
    assert any("RETRY_BURST_HIGH" in s for s in res["signals"])
    assert any("OFF_PEAK_AUTOMATION_BURST" in s for s in res["signals"])


def test_linked_entity_signals() -> None:
    event = {
        "mandate_id": "MND-1004",
        "merchant_id": "MRC-SHELL-77",
        "merchant_name": "EasyRewards Club",
        "merchant_vpa": "easyrewards@paytm",
        "debit_amount": 999.0,
        "baseline_amount": 199.0,
        "cadence": "monthly",
        "debits_last_24h": 2,
        "retry_count": 1,
        "utr_number": "UTR202701040999",
        "debit_timestamp": "2027-01-04T14:20:00Z",
        "shared_payees": ["collect-ring-07@upi"],
        "linked_urls": ["https://renew-fast.example/mandate"],
        "related_mandates": ["MND-8821", "MND-8840"],
    }
    res = score_mandate_event(event)
    _assert_valid_output(res)
    assert res["decision"] == "high_priority_review"
    assert res["escalation_recommended"] is True
    assert any("ENTITY_GRAPH_RELATIONSHIP_RISK" in s for s in res["signals"])
    assert any("GRAPH_SHARED_PAYEE" in s for s in res["entity_graph_signals"])
    assert any("GRAPH_LINKED_URL" in s for s in res["entity_graph_signals"])
    assert any("GRAPH_RELATED_MANDATE" in s for s in res["entity_graph_signals"])
    assert any("GRAPH_MULTI_ENTITY_CONNECTION" in s for s in res["entity_graph_signals"])
    assert len(res["linked_case_candidates"]) == 4


def test_benign_restraint_and_suspicious_with_counter_evidence() -> None:
    benign_upgrade = {
        "mandate_id": "MND-1005",
        "merchant_id": "MRC-BENIGN-12",
        "merchant_name": "EduLearn Annual Pass",
        "merchant_vpa": "edulearn@okhdfcbank",
        "debit_amount": 599.0,
        "baseline_amount": 199.0,
        "cadence": "monthly",
        "debits_last_24h": 1,
        "retry_count": 0,
        "merchant_verified_benign": True,
        "prior_user_notice": True,
        "utr_number": "UTR202701050599",
        "debit_timestamp": "2027-01-05T08:05:00Z",
        "recent_debits": [
            {"debit_timestamp": "2026-11-05T08:05:00Z", "debit_amount": 199.0, "status": "settled"},
            {"debit_timestamp": "2026-12-05T08:05:00Z", "debit_amount": 199.0, "status": "settled"},
        ],
    }
    res = score_mandate_event(benign_upgrade)
    _assert_valid_output(res)
    assert res["decision"] == "review"
    assert res["restraint_applied"] is True
    assert res["escalation_recommended"] is False
    assert any("MERCHANT_VERIFIED_BENIGN" in c for c in res["counter_evidence"])
    assert any("PRIOR_USER_NOTICE_RECORDED" in c for c in res["counter_evidence"])

    # High-risk event with linked entities must NOT suppress escalation even if benign flags are set
    ring_with_notice = dict(benign_upgrade)
    ring_with_notice["shared_payees"] = ["ring@syntheticupi"]
    ring_res = score_mandate_event(ring_with_notice)
    assert ring_res["decision"] == "high_priority_review"
    assert ring_res["restraint_applied"] is False
    assert ring_res["escalation_recommended"] is True
    assert len(ring_res["entity_graph_signals"]) >= 1


def test_incomplete_baseline_missing_metadata_and_empty_history_reduce_confidence() -> None:
    incomplete = {
        "mandate_id": "MND-INC",
        "merchant_id": "MRC-INC",
        "merchant_name": "New Subscription",
        "debit_amount": 399.0,
        "baseline_amount": None,
        "recent_debits": [],
    }
    res = score_mandate_event(incomplete)
    _assert_valid_output(res)
    assert res["confidence_score"] < 0.50
    assert res["risk_score"] < REVIEW_THRESHOLD
    assert res["decision"] == "review"
    assert res["restraint_applied"] is True
    assert res["escalation_recommended"] is False
    assert "missing_baseline_amount" in res["missing_data_flags"]
    assert "insufficient_history" in res["missing_data_flags"]
    assert "missing_utr_number" in res["missing_data_flags"]
    assert "missing_merchant_vpa" in res["missing_data_flags"]


def test_deterministic_zero_leakage_and_m1_coverage() -> None:
    records = generate_synthetic_dataset(seed=42, samples_per_category=10)
    for rec in records:
        r1 = score_mandate_event(rec.event)
        r2 = score_mandate_event(rec.event)
        assert r1 == r2
        _assert_valid_output(r1)

        # Label leakage check
        tampered = dict(rec.event)
        tampered["label"] = "benign"
        tampered["expected_tier"] = "normal"
        tampered["scenario_tag"] = "A_normal"
        assert score_mandate_event(tampered) == r1

        with pytest.raises(ValueError):
            score_mandate_event(rec.to_dict())

    detailed = evaluate_mandate_rules(records[1].event)
    assert "signal_details" in detailed
    assert "counter_evidence_details" in detailed


def test_backend_detection_output_compatibility_if_installed() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = repo_root / "backend"
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    pydantic = pytest.importorskip("pydantic")
    assert pydantic is not None
    from app.schemas.analyze import DetectionOutput

    for rec in generate_synthetic_dataset(seed=42, samples_per_category=5):
        out = score_mandate_event(rec.event)
        model = DetectionOutput(**out)
        assert model.engine == ENGINE_NAME
        assert 0.0 <= model.risk_score <= 1.0
        assert 0.0 <= model.confidence_score <= 1.0
