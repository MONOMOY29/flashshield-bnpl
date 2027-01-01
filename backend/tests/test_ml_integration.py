import importlib
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.schemas.analyze import MandateEventInput
from app.services import ml_adapter


def test_backend_invokes_data_ml_adapter_and_persists_audit(
    client: TestClient,
    user_headers: dict[str, str],
    analyst_headers: dict[str, str],
) -> None:
    # Unauthenticated request must still be rejected
    unauth = client.post(
        "/analyze",
        json={
            "event": {
                "mandate_id": "MND-UNAUTH",
                "merchant_id": "MRC-UNAUTH",
                "merchant_name": "Unauth Test",
                "debit_amount": 199.0,
            },
            "consent": {"trace": False, "share": False, "link": False},
        },
    )
    assert unauth.status_code == 401

    presets = client.get("/analyze/presets", headers=user_headers).json()
    b = presets["B_amount_change"]
    resp = client.post(
        "/analyze",
        json={"event": b["event"], "consent": b["consent"]},
        headers=user_headers,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()

    assert body["detection"]["engine"] == "data_ml_rules_graph_v1"
    assert body["detection"]["decision"] == "high_priority_review"
    assert body["detection"]["escalation_recommended"] is True
    assert body["requires_human_approval"] is True
    assert body["auto_action_taken"] is False

    # Persisted record retrievable via GET /analyze/{id}
    fetched = client.get(f"/analyze/{body['analysis_id']}", headers=user_headers)
    assert fetched.status_code == 200
    assert fetched.json()["detection"]["engine"] == "data_ml_rules_graph_v1"

    # Audit log records selected engine
    logs = client.get(
        "/audit/logs",
        params={"event_type": "ANALYSIS_CREATED", "limit": 10},
        headers=analyst_headers,
    )
    assert logs.status_code == 200
    assert any(
        item["resource_id"] == body["analysis_id"]
        and item["details"].get("engine") == "data_ml_rules_graph_v1"
        for item in logs.json()
    )


def test_restrained_review_and_strong_graph_safeguard_end_to_end(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()

    # E_false_positive remains visible as review, restrained, and not recommended for escalation
    e = presets["E_false_positive"]
    e_resp = client.post(
        "/analyze",
        json={"event": e["event"], "consent": e["consent"]},
        headers=user_headers,
    )
    assert e_resp.status_code == 201, e_resp.text
    e_det = e_resp.json()["detection"]
    assert e_det["engine"] == "data_ml_rules_graph_v1"
    assert e_det["decision"] == "review"
    assert e_det["restraint_applied"] is True
    assert e_det["escalation_recommended"] is False
    assert e_resp.json()["auto_action_taken"] is False

    # Strong graph evidence + benign flags cannot be suppressed
    suppressed_attempt = dict(e["event"])
    suppressed_attempt["mandate_id"] = "MND-GRAPH-SAFEGUARD"
    suppressed_attempt["shared_payees"] = ["collect-ring-07@upi"]
    suppressed_attempt["linked_urls"] = ["https://renew-fast.example/mandate"]

    g_resp = client.post(
        "/analyze",
        json={
            "event": suppressed_attempt,
            "consent": {"trace": True, "share": True, "link": True},
        },
        headers=user_headers,
    )
    assert g_resp.status_code == 201, g_resp.text
    g_det = g_resp.json()["detection"]
    assert g_det["engine"] == "data_ml_rules_graph_v1"
    assert g_det["decision"] == "high_priority_review"
    assert g_det["restraint_applied"] is False
    assert g_det["escalation_recommended"] is True
    assert len(g_det["entity_graph_signals"]) >= 3
    assert len(g_det["linked_case_candidates"]) >= 2

    # Consent-scoped + human-approved Recovery Ring handoff preserves evidence & guardrails
    tok = client.post(
        f"/escalations/request-approval/{g_resp.json()['analysis_id']}",
        headers=user_headers,
    ).json()["approval_token"]
    esc = client.post(
        "/escalations",
        json={
            "analysis_id": g_resp.json()["analysis_id"],
            "approval_token": tok,
            "reviewer_note": "M6 graph handoff verification",
        },
        headers=user_headers,
    )
    assert esc.status_code == 201, esc.text
    rr = esc.json()["recovery_ring"]
    pkt = rr["evidence_packet"]
    assert pkt["detection_summary"]["engine"] == "data_ml_rules_graph_v1"
    assert pkt["detection_summary"]["escalation_recommended"] is True
    assert pkt["detection_summary"]["restraint_applied"] is False
    assert "explanation" in pkt["detection_summary"]
    assert rr["utr_check"]["passed"] is True
    assert rr["fifo_trace"]["hop_count"] >= 2
    assert len(pkt["link_context"]["entity_graph_signals"]) >= 3
    assert len(pkt["link_context"]["linked_case_candidates"]) >= 2
    assert "no live bank/NPCI calls" in rr["guardrail_notice"]


def test_ml_adapter_fallback_and_exception_propagation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sample_event = MandateEventInput(
        mandate_id="MND-FALLBACK",
        merchant_id="MRC-FALLBACK",
        merchant_name="Fallback Co",
        debit_amount=799.0,
        baseline_amount=199.0,
        payee_metadata_changed=True,
    )

    # 1. Missing data_ml.adapter falls back safely to backend_fallback_rules_v1
    real_import = importlib.import_module

    def _missing_adapter(name: str, *args: Any, **kwargs: Any) -> Any:
        if name == "data_ml.adapter":
            err = ModuleNotFoundError("No module named 'data_ml.adapter'")
            err.name = "data_ml.adapter"
            raise err
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(ml_adapter.importlib, "import_module", _missing_adapter)
    fallback_out = ml_adapter.run_detection(sample_event)
    assert fallback_out.engine == "backend_fallback_rules_v1"
    assert fallback_out.decision == "high_priority_review"

    # 2. Genuine runtime exceptions inside data_ml.adapter must NOT be masked as fallback
    monkeypatch.setattr(ml_adapter.importlib, "import_module", real_import)

    def _failing_analyze(_event_dict: dict[str, Any]) -> dict[str, Any]:
        raise ValueError("unexpected detector bug")

    monkeypatch.setattr("data_ml.adapter.analyze_event", _failing_analyze)
    with pytest.raises(ValueError, match="unexpected detector bug"):
        ml_adapter.run_detection(sample_event)


def test_consent_ordering_and_zero_invocation_spies(
    client: TestClient,
    user_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api import analyze as analyze_api
    from app.api import escalations as escalations_api

    # 1. Unauthenticated /analyze must not invoke run_detection
    det_calls: list[MandateEventInput] = []
    orig_run_detection = analyze_api.run_detection

    def _spy_detection(ev: MandateEventInput) -> Any:
        det_calls.append(ev)
        return orig_run_detection(ev)

    monkeypatch.setattr(analyze_api, "run_detection", _spy_detection)

    unauth = client.post(
        "/analyze",
        json={
            "event": {
                "mandate_id": "MND-SPY-0",
                "merchant_id": "MRC-SPY-0",
                "merchant_name": "Spy Co",
                "debit_amount": 199.0,
            },
            "consent": {"trace": True, "share": True, "link": True},
        },
    )
    assert unauth.status_code == 401
    assert len(det_calls) == 0

    # 2. Denied link/trace scopes strip unconsented fields BEFORE detector runs
    presets = client.get("/analyze/presets", headers=user_headers).json()
    d_event = presets["D_linked_incident"]["event"]

    resp_no_link_no_trace = client.post(
        "/analyze",
        json={
            "event": d_event,
            "consent": {"trace": False, "share": False, "link": False},
        },
        headers=user_headers,
    )
    assert resp_no_link_no_trace.status_code == 201
    assert len(det_calls) == 1
    passed_event = det_calls[0]
    assert passed_event.shared_payees == []
    assert passed_event.linked_urls == []
    assert passed_event.related_mandates == []
    assert passed_event.utr_number is None
    assert passed_event.recent_debits == []
    det_body = resp_no_link_no_trace.json()["detection"]
    assert det_body["entity_graph_signals"] == []
    assert det_body["linked_case_candidates"] == []

    # 3. Denied share consent on /escalations results in 0 Recovery Ring invocations
    rr_calls: list[dict[str, Any]] = []
    orig_dispatch = escalations_api.dispatch_to_recovery_ring

    def _spy_dispatch(**kwargs: Any) -> Any:
        rr_calls.append(kwargs)
        return orig_dispatch(**kwargs)

    monkeypatch.setattr(escalations_api, "dispatch_to_recovery_ring", _spy_dispatch)

    analysis_id = resp_no_link_no_trace.json()["analysis_id"]
    tok = client.post(
        f"/escalations/request-approval/{analysis_id}",
        headers=user_headers,
    ).json()["approval_token"]

    denied_esc = client.post(
        "/escalations",
        json={"analysis_id": analysis_id, "approval_token": tok},
        headers=user_headers,
    )
    assert denied_esc.status_code == 403
    assert len(rr_calls) == 0


def test_consent_scopes_enforced_independently_and_missing_denied_audit(
    client: TestClient,
    user_headers: dict[str, str],
    analyst_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy import func, select
    from app.api import analyze as analyze_api
    from app.api import escalations as escalations_api
    from app.db.session import SessionLocal
    from app.models.entities import AnalysisRecord, EscalationCase

    det_calls: list[MandateEventInput] = []
    orig_run_detection = analyze_api.run_detection

    def _spy_detection(ev: MandateEventInput) -> Any:
        det_calls.append(ev)
        return orig_run_detection(ev)

    rr_calls: list[dict[str, Any]] = []
    orig_dispatch = escalations_api.dispatch_to_recovery_ring

    def _spy_dispatch(**kwargs: Any) -> Any:
        rr_calls.append(kwargs)
        return orig_dispatch(**kwargs)

    monkeypatch.setattr(analyze_api, "run_detection", _spy_detection)
    monkeypatch.setattr(escalations_api, "dispatch_to_recovery_ring", _spy_dispatch)

    presets = client.get("/analyze/presets", headers=user_headers).json()
    d_event = dict(presets["D_linked_incident"]["event"])
    d_event["recent_debits"] = [
        {"debit_timestamp": "2026-12-04T14:20:00Z", "debit_amount": 199.0, "status": "settled"}
    ]

    # A. link=False, trace=True -> link fields stripped, trace fields preserved
    det_calls.clear()
    r_trace_only = client.post(
        "/analyze",
        json={"event": d_event, "consent": {"trace": True, "share": False, "link": False}},
        headers=user_headers,
    )
    assert r_trace_only.status_code == 201
    assert len(det_calls) == 1
    assert det_calls[0].shared_payees == []
    assert det_calls[0].linked_urls == []
    assert det_calls[0].related_mandates == []
    assert det_calls[0].utr_number == d_event["utr_number"]
    assert len(det_calls[0].recent_debits) == 1
    assert r_trace_only.json()["detection"]["entity_graph_signals"] == []

    # B. link=True, trace=False -> trace fields stripped, link fields preserved
    det_calls.clear()
    r_link_only = client.post(
        "/analyze",
        json={"event": d_event, "consent": {"trace": False, "share": False, "link": True}},
        headers=user_headers,
    )
    assert r_link_only.status_code == 201
    assert len(det_calls) == 1
    assert det_calls[0].utr_number is None
    assert det_calls[0].recent_debits == []
    assert det_calls[0].shared_payees == d_event["shared_payees"]
    assert det_calls[0].linked_urls == d_event["linked_urls"]
    assert len(r_link_only.json()["detection"]["entity_graph_signals"]) >= 3

    # C. Missing consent field & invalid/bypass consent -> 0 detector calls on invalid, 0 escalation on missing
    db = SessionLocal()
    try:
        before_analyses = db.execute(select(func.count(AnalysisRecord.id))).scalar_one()
        before_escalations = db.execute(select(func.count(EscalationCase.id))).scalar_one()
    finally:
        db.close()

    det_calls.clear()
    bad_bypass = client.post(
        "/analyze",
        json={"event": d_event, "consent": {"trace": True, "share": True, "link": True, "bypass_consent": True}},
        headers=user_headers,
    )
    assert bad_bypass.status_code == 422
    assert len(det_calls) == 0

    db = SessionLocal()
    try:
        after_bypass_analyses = db.execute(select(func.count(AnalysisRecord.id))).scalar_one()
    finally:
        db.close()
    assert after_bypass_analyses == before_analyses

    # Missing consent defaults to {trace: False, share: False, link: False}:
    # trace & link stripped before detection, and escalation is denied (403, 0 Recovery Ring calls, 0 EscalationCase)
    det_calls.clear()
    missing_consent_resp = client.post("/analyze", json={"event": d_event}, headers=user_headers)
    assert missing_consent_resp.status_code == 201
    assert len(det_calls) == 1
    assert det_calls[0].utr_number is None
    assert det_calls[0].shared_payees == []
    assert missing_consent_resp.json()["consent_preview"]["can_escalate"] is False

    aid = missing_consent_resp.json()["analysis_id"]
    tok = client.post(f"/escalations/request-approval/{aid}", headers=user_headers).json()["approval_token"]
    rr_calls.clear()
    esc_denied = client.post("/escalations", json={"analysis_id": aid, "approval_token": tok}, headers=user_headers)
    assert esc_denied.status_code == 403
    assert len(rr_calls) == 0

    db = SessionLocal()
    try:
        after_escalations = db.execute(select(func.count(EscalationCase.id))).scalar_one()
    finally:
        db.close()
    assert after_escalations == before_escalations

    logs = client.get("/audit/logs", params={"event_type": "CONSENT_DENIED", "limit": 5}, headers=analyst_headers)
    assert logs.status_code == 200
    assert any(entry["resource_id"] == aid for entry in logs.json())
