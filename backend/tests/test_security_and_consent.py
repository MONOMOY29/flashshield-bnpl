import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal


def test_health_and_unauthenticated_blocked(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    assert client.get("/analyze").status_code == 401
    assert client.get("/escalations").status_code == 401
    assert client.get("/audit/logs").status_code == 401


def test_self_registration_ignores_role_hints_and_rbac_enforced(
    client: TestClient,
    user_headers: dict[str, str],
    analyst_headers: dict[str, str],
) -> None:
    reg = client.post(
        "/auth/register",
        json={
            "username": "judge_tester_1",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["role"] == "user"

    # Regular user blocked from analyst/admin endpoints
    assert client.get("/auth/admin-check", headers=user_headers).status_code == 403
    assert client.get("/audit/logs", headers=user_headers).status_code == 403
    assert client.get("/audit/verify", headers=user_headers).status_code == 403

    # Analyst allowed
    assert client.get("/auth/admin-check", headers=analyst_headers).status_code == 200
    assert client.get("/audit/logs", headers=analyst_headers).status_code == 200


def test_all_five_demo_scenarios_and_restraint(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()
    expected = {
        "A_normal": "normal",
        "B_amount_change": "high_priority_review",
        "C_frequency_shift": "high_priority_review",
        "D_linked_incident": "high_priority_review",
        "E_false_positive": "review",
    }

    for scenario_key, expected_decision in expected.items():
        resp = client.post(
            "/analyze",
            json={
                "event": presets[scenario_key]["event"],
                "consent": presets[scenario_key]["consent"],
            },
            headers=user_headers,
        )
        assert resp.status_code == 201, f"{scenario_key}: {resp.text}"
        body = resp.json()
        assert body["detection"]["decision"] == expected_decision
        assert body["requires_human_approval"] is True
        assert body["auto_action_taken"] is False

        if scenario_key == "E_false_positive":
            assert body["detection"]["restraint_applied"] is True
            assert body["detection"]["escalation_recommended"] is False
            assert len(body["detection"]["counter_evidence"]) >= 2


def test_client_bypass_hints_rejected(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()

    bad_analyze = client.post(
        "/analyze",
        json={
            "event": presets["B_amount_change"]["event"],
            "consent": {"trace": True, "share": True, "link": False, "bypass_consent": True},
        },
        headers=user_headers,
    )
    assert bad_analyze.status_code == 422

    bad_escalate = client.post(
        "/escalations",
        json={
            "analysis_id": "fake-id",
            "approval_token": "appr_fake_token_123456",
            "auto_approve": True,
        },
        headers=user_headers,
    )
    assert bad_escalate.status_code == 422


def test_consent_gate_blocks_without_share_and_strips_unconsented_scopes(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()
    d_event = presets["D_linked_incident"]["event"]

    # 1. share=False must block escalation (403)
    no_share = client.post(
        "/analyze",
        json={"event": d_event, "consent": {"trace": True, "share": False, "link": True}},
        headers=user_headers,
    ).json()
    tok_no_share = client.post(
        f"/escalations/request-approval/{no_share['analysis_id']}",
        headers=user_headers,
    ).json()["approval_token"]

    blocked = client.post(
        "/escalations",
        json={"analysis_id": no_share["analysis_id"], "approval_token": tok_no_share},
        headers=user_headers,
    )
    assert blocked.status_code == 403

    # 2. share=True, trace=False, link=False -> strips trace_context and link_context
    share_only = client.post(
        "/analyze",
        json={"event": d_event, "consent": {"trace": False, "share": True, "link": False}},
        headers=user_headers,
    ).json()
    tok_share_only = client.post(
        f"/escalations/request-approval/{share_only['analysis_id']}",
        headers=user_headers,
    ).json()["approval_token"]

    esc = client.post(
        "/escalations",
        json={"analysis_id": share_only["analysis_id"], "approval_token": tok_share_only},
        headers=user_headers,
    )
    assert esc.status_code == 201, esc.text
    esc_body = esc.json()
    assert esc_body["allowed_scopes"] == ["share"]
    assert "trace_context" not in esc_body["scoped_payload"]
    assert "link_context" not in esc_body["scoped_payload"]
    assert esc_body["recovery_ring"]["utr_check"]["status"] == "skipped_no_trace_consent"
    assert any(f.startswith("trace:") for f in esc_body["stripped_fields"])
    assert any(f.startswith("link:") for f in esc_body["stripped_fields"])


def test_approval_token_binding_and_single_use(
    client: TestClient,
    user_headers: dict[str, str],
    analyst_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()
    payload = {
        "event": presets["B_amount_change"]["event"],
        "consent": presets["B_amount_change"]["consent"],
    }
    a1 = client.post("/analyze", json=payload, headers=user_headers).json()["analysis_id"]
    a2 = client.post("/analyze", json=payload, headers=user_headers).json()["analysis_id"]

    tok_a1 = client.post(
        f"/escalations/request-approval/{a1}",
        headers=user_headers,
    ).json()["approval_token"]

    # Wrong user cannot use demo_user's approval token
    wrong_user = client.post(
        "/escalations",
        json={"analysis_id": a1, "approval_token": tok_a1},
        headers=analyst_headers,
    )
    assert wrong_user.status_code == 403

    # Wrong analysis_id rejected
    wrong_analysis = client.post(
        "/escalations",
        json={"analysis_id": a2, "approval_token": tok_a1},
        headers=user_headers,
    )
    assert wrong_analysis.status_code == 403

    # Valid use succeeds once
    ok = client.post(
        "/escalations",
        json={"analysis_id": a1, "approval_token": tok_a1},
        headers=user_headers,
    )
    assert ok.status_code == 201, ok.text

    # Replay rejected with 409
    replay = client.post(
        "/escalations",
        json={"analysis_id": a1, "approval_token": tok_a1},
        headers=user_headers,
    )
    assert replay.status_code == 409


def test_scenario_d_full_escalation_and_packet_latency(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()
    d = presets["D_linked_incident"]
    analysis_id = client.post(
        "/analyze",
        json={"event": d["event"], "consent": d["consent"]},
        headers=user_headers,
    ).json()["analysis_id"]
    appr_token = client.post(
        f"/escalations/request-approval/{analysis_id}",
        headers=user_headers,
    ).json()["approval_token"]

    start = time.perf_counter()
    resp = client.post(
        "/escalations",
        json={
            "analysis_id": analysis_id,
            "approval_token": appr_token,
            "intake_language": "hi",
            "reviewer_note": "Linked payee ring confirmed",
        },
        headers=user_headers,
    )
    elapsed_sec = time.perf_counter() - start

    assert resp.status_code == 201, resp.text
    assert elapsed_sec < 1.0, f"Evidence packet generation too slow: {elapsed_sec:.3f}s"

    data = resp.json()
    rr = data["recovery_ring"]
    assert rr["intake_language"] == "hi"
    assert rr["utr_check"]["passed"] is True
    assert rr["fifo_trace"]["hop_count"] >= 2
    assert "link_context" in data["scoped_payload"]
    assert "no live bank/NPCI calls" in rr["guardrail_notice"]


def test_audit_log_immutability_and_hash_chain(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    db = SessionLocal()
    try:
        with pytest.raises(IntegrityError):
            db.execute(text("DELETE FROM audit_logs WHERE id = 1"))
            db.commit()
        db.rollback()

        with pytest.raises(IntegrityError):
            db.execute(text("UPDATE audit_logs SET event_type = 'TAMPERED' WHERE id = 1"))
            db.commit()
        db.rollback()
    finally:
        db.close()

    verify = client.get("/audit/verify", headers=analyst_headers)
    assert verify.status_code == 200, verify.text
    body = verify.json()
    assert body["valid"] is True
    assert body["checked_entries"] > 0
    assert body["tampered_at_id"] is None
