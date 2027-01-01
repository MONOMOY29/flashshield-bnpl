"""Tests for M5 evaluation framework, ranking metrics, leakage isolation, and reports."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest

from data_ml.evaluate import (
    CANDIDATE_NUMERIC_FEATURES,
    compute_average_precision,
    compute_confusion_and_metrics,
    compute_roc_auc,
    evaluate_detector,
    load_and_validate_dataset,
    render_markdown_report,
    write_benchmark_reports,
)
from data_ml.features import LEAKAGE_KEYS


def _assert_all_numbers_finite(obj: Any) -> None:
    if isinstance(obj, dict):
        for v in obj.values():
            _assert_all_numbers_finite(v)
    elif isinstance(obj, list):
        for v in obj:
            _assert_all_numbers_finite(v)
    elif isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float found: {obj}"


def test_confusion_matrix_and_zero_denominator_handling() -> None:
    m = compute_confusion_and_metrics([1, 1, 0, 0], [1, 0, 1, 0])
    assert m["confusion_matrix"] == {"tp": 1, "fp": 1, "tn": 1, "fn": 1}
    assert m["precision"] == 0.5
    assert m["recall"] == 0.5
    assert m["f1"] == 0.5
    assert m["specificity"] == 0.5
    assert m["false_positive_rate"] == 0.5
    assert m["accuracy"] == 0.5
    assert m["balanced_accuracy"] == 0.5

    # All-negative ground truth + all-negative predictions => recall/precision undefined, handled safely
    zero_m = compute_confusion_and_metrics([0, 0], [0, 0])
    assert zero_m["precision"] == 0.0
    assert zero_m["recall"] == 0.0
    assert zero_m["f1"] == 0.0
    assert "precision" in zero_m["undefined_metrics"]
    assert "recall" in zero_m["undefined_metrics"]


def test_roc_auc_and_average_precision_calculations() -> None:
    # Perfect ranking
    assert compute_roc_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == 1.0
    assert compute_average_precision([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == 1.0

    # Tied scores must not depend on input order
    # Positives at {0.5, 0.2}, negatives at {0.5, 0.8} => 1 tie (0.5) out of 4 pairs => AUC = 0.125
    auc_a = compute_roc_auc([1, 0, 1, 0], [0.5, 0.5, 0.2, 0.8])
    auc_b = compute_roc_auc([0, 1, 1, 0], [0.5, 0.5, 0.2, 0.8])
    assert auc_a == auc_b == 0.125
    assert compute_roc_auc([1, 0], [0.5, 0.5]) == 0.5

    ap_a = compute_average_precision([1, 0], [0.5, 0.5])
    ap_b = compute_average_precision([0, 1], [0.5, 0.5])
    assert ap_a == ap_b == 0.5

    # Degenerate single class returns None
    assert compute_roc_auc([0, 0], [0.1, 0.2]) is None
    assert compute_average_precision([0, 0], [0.1, 0.2]) is None


def test_empty_and_malformed_dataset_rejected(tmp_path: Path) -> None:
    empty_file = tmp_path / "empty.jsonl"
    empty_file.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load_and_validate_dataset(empty_file)

    bad_json = tmp_path / "bad.jsonl"
    bad_json.write_text("{not-json\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Malformed JSON"):
        load_and_validate_dataset(bad_json)

    missing_keys = tmp_path / "missing.jsonl"
    missing_keys.write_text('{"record_id": "1"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="missing required keys"):
        load_and_validate_dataset(missing_keys)


def test_no_leakage_and_train_test_isolation_on_m1_dataset(tmp_path: Path) -> None:
    assert set(CANDIDATE_NUMERIC_FEATURES).isdisjoint(LEAKAGE_KEYS)
    assert "scenario_tag" not in CANDIDATE_NUMERIC_FEATURES
    assert "merchant_id" not in CANDIDATE_NUMERIC_FEATURES

    records, integrity = load_and_validate_dataset()
    assert integrity["total_records"] == 210
    assert integrity["splits"]["train"]["count"] == 154
    assert integrity["splits"]["test"]["count"] == 56

    r1 = evaluate_detector(split="test", random_state=42)
    r2 = evaluate_detector(split="test", random_state=42)

    # Predictions and all metrics must be identical across repeated runs (ignoring volatile latency)
    for key in (
        "evaluation_split",
        "dataset_integrity",
        "binary_mapping",
        "per_scenario",
        "diagnostics",
    ):
        assert r1[key] == r2[key]
    assert r1["rules_engine"]["classification"] == r2["rules_engine"]["classification"]
    assert r1["rules_engine"]["ranking"] == r2["rules_engine"]["ranking"]
    assert r1["rules_engine"]["decision_tier_distribution"] == r2["rules_engine"]["decision_tier_distribution"]
    assert r1["candidate_model"]["classification"] == r2["candidate_model"]["classification"]
    assert r1["candidate_model"]["ranking"] == r2["candidate_model"]["ranking"]
    assert r1["candidate_model"]["per_record_scores"] == r2["candidate_model"]["per_record_scores"]

    _assert_all_numbers_finite(r1)

    # Verify both models evaluated the exact same 56 held-out test records
    assert r1["rules_engine"]["classification"]["total"] == 56
    assert r1["candidate_model"]["classification"]["total"] == 56
    assert len(r1["per_scenario"]) == 7

    # Verify report writing & Markdown rendering
    j_path, m_path = write_benchmark_reports(
        r1,
        json_path=tmp_path / "bench.json",
        md_path=tmp_path / "bench.md",
    )
    loaded_json = json.loads(j_path.read_text(encoding="utf-8"))
    assert loaded_json["dataset_integrity"]["sha256"] == integrity["sha256"]
    md_text = m_path.read_text(encoding="utf-8")
    assert "Rules Engine vs. Candidate Isolation Forest" in md_text
    assert render_markdown_report(r1) == md_text
