"""Tests for deterministic baseline calculation and leak-free feature extraction (M2)."""

from __future__ import annotations

import math
from typing import Any

import pytest

from data_ml.baseline import compute_baseline_summary
from data_ml.features import (
    FEATURE_CONTRACT,
    FEATURE_NAMES,
    LEAKAGE_KEYS,
    extract_features,
    get_feature_contract,
)
from data_ml.synthetic import generate_synthetic_dataset


def _assert_no_nan_or_inf(features: dict[str, Any]) -> None:
    for key, val in features.items():
        if isinstance(val, float):
            assert math.isfinite(val), f"Feature {key} is not finite: {val}"


def test_normal_recurring_event_features() -> None:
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
    feat = extract_features(event)
    assert tuple(feat.keys()) == FEATURE_NAMES
    _assert_no_nan_or_inf(feat)
    assert feat["effective_baseline_source"] == "event_baseline"
    assert feat["amount_abs_diff"] == 0.0
    assert feat["amount_rel_deviation"] == 0.0
    assert feat["amount_to_baseline_ratio"] == 1.0
    assert feat["is_multiple_debits_24h"] is False
    assert feat["is_cadence_burst"] is False
    assert feat["has_retry_burst"] is False
    assert feat["missing_metadata_count"] == 0
    assert feat["insufficient_history"] is False


def test_large_amount_deviation() -> None:
    event = {
        "mandate_id": "MND-1002",
        "merchant_id": "MRC-TRIAL-99",
        "merchant_name": "QuickFit Pro",
        "debit_amount": 799.0,
        "baseline_amount": 199.0,
        "cadence": "monthly",
        "payee_metadata_changed": True,
        "recent_debits": [
            {"debit_timestamp": "2026-11-02T11:15:00Z", "debit_amount": 199.0, "status": "settled"},
            {"debit_timestamp": "2026-12-02T11:15:00Z", "debit_amount": 201.0, "status": "settled"},
        ],
    }
    feat = extract_features(event)
    _assert_no_nan_or_inf(feat)
    assert feat["amount_abs_diff"] == 600.0
    assert feat["amount_to_baseline_ratio"] == pytest.approx(799.0 / 199.0, rel=1e-5)
    assert feat["amount_rel_deviation"] == pytest.approx(600.0 / 199.0, rel=1e-5)
    assert feat["history_zscore"] is not None and feat["history_zscore"] > 100.0
    assert feat["payee_metadata_changed"] is True


def test_missing_and_zero_baseline_distinguished_without_division_error() -> None:
    missing_ev = {
        "mandate_id": "MND-MISS",
        "merchant_id": "MRC-MISS",
        "merchant_name": "New Merchant",
        "debit_amount": 500.0,
        "baseline_amount": None,
        "recent_debits": [],
    }
    f_miss = extract_features(missing_ev)
    _assert_no_nan_or_inf(f_miss)
    assert f_miss["missing_baseline_amount"] is True
    assert f_miss["zero_or_invalid_baseline_amount"] is False
    assert f_miss["effective_baseline_source"] == "unavailable"
    assert f_miss["amount_abs_diff"] is None
    assert f_miss["amount_rel_deviation"] is None
    assert f_miss["amount_to_baseline_ratio"] is None

    zero_ev = {
        "mandate_id": "MND-ZERO",
        "merchant_id": "MRC-ZERO",
        "merchant_name": "Zero Baseline Merchant",
        "debit_amount": 500.0,
        "baseline_amount": 0.0,
        "recent_debits": [],
    }
    f_zero = extract_features(zero_ev)
    _assert_no_nan_or_inf(f_zero)
    assert f_zero["missing_baseline_amount"] is False
    assert f_zero["zero_or_invalid_baseline_amount"] is True
    assert f_zero["effective_baseline_source"] == "unavailable"
    assert f_zero["amount_to_baseline_ratio"] is None


def test_history_median_fallback_when_event_baseline_missing() -> None:
    event = {
        "mandate_id": "MND-HIST-FALLBACK",
        "merchant_id": "MRC-HIST",
        "merchant_name": "Hist Merchant",
        "debit_amount": 400.0,
        "baseline_amount": None,
        "recent_debits": [
            {"debit_timestamp": "2026-11-01T10:00:00Z", "debit_amount": 200.0, "status": "settled"},
            {"debit_timestamp": "2026-12-01T10:00:00Z", "debit_amount": 200.0, "status": "settled"},
        ],
    }
    feat = extract_features(event)
    assert feat["missing_baseline_amount"] is True
    assert feat["effective_baseline_source"] == "history_median"
    assert feat["effective_baseline_amount"] == 200.0
    assert feat["amount_to_baseline_ratio"] == 2.0


def test_missing_optional_fields_and_metadata_counts() -> None:
    minimal_ev = {
        "mandate_id": "MND-MIN",
        "merchant_id": "MRC-MIN",
        "merchant_name": "Minimal Co",
        "debit_amount": 250.0,
    }
    feat = extract_features(minimal_ev)
    _assert_no_nan_or_inf(feat)
    assert feat["missing_baseline_amount"] is True
    assert feat["missing_utr_number"] is True
    assert feat["missing_merchant_vpa"] is True
    assert feat["missing_debit_timestamp"] is True
    assert feat["insufficient_history"] is True
    assert feat["missing_metadata_count"] == 4
    assert feat["shared_payee_count"] == 0
    assert feat["has_entity_links"] is False


def test_failed_retried_and_multiple_recent_transactions() -> None:
    event = {
        "mandate_id": "MND-BURST",
        "merchant_id": "MRC-BURST",
        "merchant_name": "Burst Co",
        "debit_amount": 300.0,
        "baseline_amount": 250.0,
        "cadence": "monthly",
        "debits_last_24h": 4,
        "retry_count": 5,
        "debit_timestamp": "2027-01-03T02:30:00Z",
        "recent_debits": [
            {"debit_timestamp": "2027-01-02T20:00:00Z", "debit_amount": 250.0, "status": "failed"},
            {"debit_timestamp": "2027-01-02T22:00:00Z", "debit_amount": 250.0, "status": "retried", "retry_count": 2},
            {"debit_timestamp": "2027-01-03T00:30:00Z", "debit_amount": 250.0, "status": "retried", "retry_count": 1},
        ],
        "shared_payees": ["ring@syntheticupi"],
        "linked_urls": ["https://example.invalid/r"],
        "related_mandates": ["MND-X1", "MND-X2"],
    }
    feat = extract_features(event)
    _assert_no_nan_or_inf(feat)
    assert feat["recent_debit_count"] == 3
    assert feat["history_failed_count"] == 1
    assert feat["history_retried_count"] == 2
    assert feat["history_window_hours"] == pytest.approx(4.5)
    assert feat["history_min_interval_hours"] == pytest.approx(2.0)
    assert feat["cadence_expected_hours"] == 720.0
    assert feat["cadence_interval_ratio"] == pytest.approx(2.0 / 720.0, abs=1e-6)
    assert feat["is_multiple_debits_24h"] is True
    assert feat["is_cadence_burst"] is True
    assert feat["has_retry_burst"] is True
    assert feat["is_off_peak_hour_utc"] is True
    assert feat["shared_payee_count"] == 1
    assert feat["linked_url_count"] == 1
    assert feat["related_mandate_count"] == 2
    assert feat["total_entity_link_count"] == 4
    assert feat["has_entity_links"] is True


def test_deterministic_and_no_leakage_across_m1_dataset() -> None:
    records = generate_synthetic_dataset(seed=42, samples_per_category=10)
    contract_names = {entry["name"] for entry in get_feature_contract()}
    assert contract_names == set(FEATURE_NAMES)
    assert len(FEATURE_CONTRACT) == len(FEATURE_NAMES)
    assert contract_names.isdisjoint(LEAKAGE_KEYS)
    assert "scenario_tag" not in contract_names

    for rec in records:
        f1 = extract_features(rec.event)
        f2 = extract_features(rec.event)
        assert f1 == f2
        assert tuple(f1.keys()) == FEATURE_NAMES
        _assert_no_nan_or_inf(f1)

        # Even if leakage keys are injected into an event dict, they must never affect output
        polluted = dict(rec.event)
        polluted["label"] = "suspicious"
        polluted["expected_tier"] = "high_priority_review"
        polluted["scenario_tag"] = "TAMPERED"
        assert extract_features(polluted) == f1

        # Passing the outer dataset wrapper must raise ValueError
        with pytest.raises(ValueError):
            extract_features(rec.to_dict())

    # Baseline summary direct sanity check
    summary = compute_baseline_summary(records[0].event)
    assert summary.debit_amount > 0
