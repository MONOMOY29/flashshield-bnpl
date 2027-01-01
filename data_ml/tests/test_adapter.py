"""Direct tests for data_ml.adapter.analyze_event compatibility (M6)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from data_ml.adapter import analyze_event
from data_ml.detect import ENGINE_NAME


def test_adapter_covers_core_scenarios_and_determinism() -> None:
    normal = {
        "mandate_id": "MND-ADP-1",
        "merchant_id": "MRC-ADP-1",
        "merchant_name": "StreamBox",
        "merchant_vpa": "streambox@okaxis",
        "debit_amount": 199.0,
        "baseline_amount": 199.0,
        "cadence": "monthly",
        "utr_number": "UTR202701010001",
        "debit_timestamp": "2027-01-01T09:00:00Z",
    }
    res1 = analyze_event(normal)
    res2 = analyze_event(normal)
    assert res1 == res2
    assert res1["engine"] == ENGINE_NAME
    assert res1["decision"] == "normal"
    assert res1["escalation_recommended"] is False

    amount_jump = {
        **normal,
        "mandate_id": "MND-ADP-2",
        "debit_amount": 799.0,
        "payee_metadata_changed": True,
    }
    jump_res = analyze_event(amount_jump)
    assert jump_res["decision"] == "high_priority_review"
    assert jump_res["escalation_recommended"] is True
    assert any("AMOUNT_SPIKE_HIGH" in s for s in jump_res["signals"])

    cadence_retry = {
        **normal,
        "mandate_id": "MND-ADP-3",
        "debits_last_24h": 4,
        "retry_count": 4,
        "debit_timestamp": "2027-01-03T03:00:00Z",
    }
    cr_res = analyze_event(cadence_retry)
    assert cr_res["decision"] == "high_priority_review"
    assert any("CADENCE_BURST_24H" in s for s in cr_res["signals"])
    assert any("RETRY_BURST_HIGH" in s for s in cr_res["signals"])

    linked = {
        **normal,
        "mandate_id": "MND-ADP-4",
        "debit_amount": 999.0,
        "shared_payees": ["ring@syntheticupi"],
        "linked_urls": ["https://renew-fast.example/mandate"],
        "related_mandates": ["MND-8821"],
    }
    link_res = analyze_event(linked)
    assert link_res["decision"] == "high_priority_review"
    assert len(link_res["entity_graph_signals"]) >= 3
    assert len(link_res["linked_case_candidates"]) == 3

    restraint = {
        **normal,
        "mandate_id": "MND-ADP-5",
        "debit_amount": 599.0,
        "merchant_verified_benign": True,
        "prior_user_notice": True,
    }
    rst_res = analyze_event(restraint)
    assert rst_res["decision"] == "review"
    assert rst_res["restraint_applied"] is True
    assert rst_res["escalation_recommended"] is False

    incomplete = {
        "mandate_id": "MND-ADP-6",
        "merchant_id": "MRC-ADP-6",
        "merchant_name": "New Merchant",
        "debit_amount": 299.0,
    }
    inc_res = analyze_event(incomplete)
    assert inc_res["decision"] == "review"
    assert inc_res["restraint_applied"] is True
    assert inc_res["escalation_recommended"] is False
    assert "missing_baseline_amount" in inc_res["missing_data_flags"]


def test_adapter_backend_pydantic_compatibility_and_error_propagation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = repo_root / "backend"
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    pydantic = pytest.importorskip("pydantic")
    assert pydantic is not None
    from app.schemas.analyze import DetectionOutput

    out = analyze_event(
        {
            "mandate_id": "MND-PYD-1",
            "merchant_id": "MRC-PYD-1",
            "merchant_name": "Test Merchant",
            "debit_amount": 799.0,
            "baseline_amount": 199.0,
            "payee_metadata_changed": True,
        }
    )
    model = DetectionOutput(**out)
    assert model.engine == ENGINE_NAME

    with pytest.raises(TypeError):
        analyze_event("not-a-dict")  # type: ignore[arg-type]

    def _boom(_event: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("simulated detector failure")

    monkeypatch.setattr("data_ml.adapter.score_mandate_event", _boom)
    with pytest.raises(RuntimeError, match="simulated detector failure"):
        analyze_event({"mandate_id": "MND-ERR", "merchant_id": "MRC-ERR", "merchant_name": "Err", "debit_amount": 100.0})
