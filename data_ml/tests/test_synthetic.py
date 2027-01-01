"""Tests for deterministic synthetic dataset generation and backend schema compatibility."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from data_ml.synthetic import (
    SCENARIO_CATEGORIES,
    export_dataset_jsonl,
    generate_synthetic_dataset,
    load_dataset_jsonl,
)

EXPECTED_EVENT_KEYS = {
    "mandate_id",
    "merchant_id",
    "merchant_name",
    "merchant_vpa",
    "merchant_category",
    "scenario_tag",
    "debit_amount",
    "baseline_amount",
    "cadence",
    "debits_last_24h",
    "retry_count",
    "payee_metadata_changed",
    "merchant_verified_benign",
    "prior_user_notice",
    "utr_number",
    "debit_timestamp",
    "recent_debits",
    "shared_payees",
    "linked_urls",
    "related_mandates",
}


def test_same_seed_is_deterministic() -> None:
    ds1 = generate_synthetic_dataset(seed=42, samples_per_category=10)
    ds2 = generate_synthetic_dataset(seed=42, samples_per_category=10)
    assert [r.to_dict() for r in ds1] == [r.to_dict() for r in ds2]


def test_different_seeds_produce_different_samples() -> None:
    ds1 = generate_synthetic_dataset(seed=42, samples_per_category=10)
    ds2 = generate_synthetic_dataset(seed=99, samples_per_category=10)
    assert [r.to_dict() for r in ds1] != [r.to_dict() for r in ds2]


def test_all_required_categories_and_labels_present() -> None:
    records = generate_synthetic_dataset(seed=42, samples_per_category=12)
    categories = {r.scenario_category for r in records}
    labels = {r.label for r in records}
    tiers = {r.expected_tier for r in records}

    assert categories == set(SCENARIO_CATEGORIES)
    assert labels == {"benign", "suspicious"}
    assert tiers == {"normal", "review", "high_priority_review"}
    assert any(r.restraint_expected and r.label == "benign" for r in records)
    assert any(r.event["baseline_amount"] is None for r in records)
    assert any(r.event["shared_payees"] and r.event["linked_urls"] for r in records)
    assert any(r.event["retry_count"] >= 3 for r in records)


def test_event_fields_types_and_consistency() -> None:
    records = generate_synthetic_dataset(seed=7, samples_per_category=8)
    for rec in records:
        ev = rec.event
        assert set(ev.keys()) == EXPECTED_EVENT_KEYS
        assert isinstance(ev["mandate_id"], str) and 2 <= len(ev["mandate_id"]) <= 64
        assert isinstance(ev["merchant_id"], str) and 2 <= len(ev["merchant_id"]) <= 64
        assert isinstance(ev["merchant_name"], str) and 1 <= len(ev["merchant_name"]) <= 128
        assert ev["debit_amount"] > 0
        assert ev["baseline_amount"] is None or ev["baseline_amount"] > 0
        assert ev["debits_last_24h"] >= 0
        assert ev["retry_count"] >= 0
        assert isinstance(ev["recent_debits"], list)
        assert rec.scenario_id == ev["scenario_tag"]
        assert "synthetic" in (ev["merchant_vpa"] or "synthetic")
        if rec.scenario_category == "normal_recurring":
            assert rec.label == "benign"
            assert rec.expected_tier == "normal"
        elif rec.scenario_category == "benign_restraint":
            assert rec.label == "benign"
            assert rec.restraint_expected is True
            assert ev["merchant_verified_benign"] is True


def test_jsonl_export_and_reload_roundtrip(tmp_path: Path) -> None:
    records = generate_synthetic_dataset(seed=123, samples_per_category=5)
    out = tmp_path / "synthetic.jsonl"
    export_dataset_jsonl(records, out)

    loaded = load_dataset_jsonl(out)
    assert len(loaded) == len(records)
    assert loaded == [r.to_dict() for r in records]


def test_backend_pydantic_schema_compatibility_if_installed() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = repo_root / "backend"
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    pydantic = pytest.importorskip("pydantic")
    assert pydantic is not None
    from app.schemas.analyze import MandateEventInput

    records = generate_synthetic_dataset(seed=42, samples_per_category=5)
    for rec in records:
        validated = MandateEventInput(**rec.event)
        assert validated.mandate_id == rec.event["mandate_id"]
