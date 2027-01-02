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
    assert client.post("/analyze", json={}).status_code == 401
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

    assert client.get("/auth/admin-check", headers=user_headers).status_code == 403
    assert client.get("/audit/logs", headers=user_headers).status_code == 403
    assert client.get("/audit/verify", headers=user_headers).status_code == 403

    assert client.get("/auth/admin-check", headers=analyst_headers).status_code == 200
    assert client.get("/audit/logs", headers=analyst_headers).status_code == 200


def test_exact_contract_six_field_payload_and_history_baseline(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    # 1. Seed a normal historical debit (INR 199)
    first = client.post(
        "/analyze",
        json={
            "user_id": "u_101",
            "mandate_id": "m_hist_baseline",
            "merchant_id": "merch_streamx",
            "amount_inr": 199,
            "timestamp": "2026-12-03T18:30:00Z",
            "consent": {"trace": True, "share": False, "link": True},
        },
        headers=user_headers,
    )
    assert first.status_code == 200, first.text
    assert first.json()["alert_level"] == "normal"
    assert first.json()["decision"] == "allow"
    assert first.json()["requires_human_approval"] is False

    # 2. Sudden jump to INR 799 on the same mandate triggers high_review from SQLite history
    jump = client.post(
        "/analyze",
        json={
            "user_id": "u_101",
            "mandate_id": "m_hist_baseline",
            "merchant_id": "merch_streamx",
            "amount_inr": 799,
            "timestamp": "2027-01-03T18:30:00Z",
            "consent": {"trace": True, "share": False, "link": True},
        },
        headers=user_headers,
    )
    assert jump.status_code == 200, jump.text
    body = jump.json()

    expected_keys = {
        "alert_level",
        "decision",
        "risk_score",
        "confidence",
        "reason_codes",
        "counter_evidence",
        "suggested_action",
        "requires_human_approval",
        "recovery_ring_eligible",
    }
    assert expected_keys.issubset(body.keys())
    assert body["alert_level"] == "high_review"
    assert body["decision"] == "recommend_decline"
    assert body["requires_human_approval"] is True
    assert body["recovery_ring_eligible"] is True
    assert any("Amount jump" in code for code in body["reason_codes"])


def test_all_five_demo_scenarios_and_restraint(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()
    expected = {
        "A_normal": "normal",
        "B_amount_change": "high_review",
        "C_frequency_shift": "high_review",
        "D_linked_incident": "high_review",
        "E_false_positive": "review",
    }

    for scenario_key, expected_level in expected.items():
        resp = client.post(
            "/analyze",
            json=presets[scenario_key]["payload"],
            headers=user_headers,
        )
        assert resp.status_code == 200, f"{scenario_key}: {resp.text}"
        body = resp.json()
        assert body["alert_level"] == expected_level
        assert body["requires_human_approval"] is (expected_level != "normal")

        if scenario_key == "E_false_positive":
            assert body["recovery_ring_eligible"] is False
            assert len(body["counter_evidence"]) >= 2


def test_client_bypass_hints_rejected(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()
    b_payload = dict(presets["B_amount_change"]["payload"])
    b_payload["consent"] = {
        "trace": True,
        "share": True,
        "link": False,
        "bypass_consent": True,
    }
    assert client.post("/analyze", json=b_payload, headers=user_headers).status_code == 422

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
    d_base = presets["D_linked_incident"]["payload"]

    # 1. share=False blocks escalation (403)
    no_share = client.post(
        "/analyze",
        json={**d_base, "consent": {"trace": True, "share": False, "link": True}},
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

    # 2. share=True, trace=False, link=False strips trace_context and link_context
    share_only = client.post(
        "/analyze",
        json={**d_base, "consent": {"trace": False, "share": True, "link": False}},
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
    b_payload = presets["B_amount_change"]["payload"]

    a1 = client.post("/analyze", json=b_payload, headers=user_headers).json()["analysis_id"]
    a2 = client.post("/analyze", json=b_payload, headers=user_headers).json()["analysis_id"]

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
    d_payload = presets["D_linked_incident"]["payload"]

    analysis_id = client.post(
        "/analyze",
        json=d_payload,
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
    assert rr["fifo_trace"]["traced_amount"] == 999.0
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


def test_ps2_trial_to_paid_jump_recommends_decline(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    resp = client.post(
        "/analyze",
        json={
            "user_id": "u_101",
            "mandate_id": "m_ps2_trial_test",
            "merchant_id": "merch_fitpulse",
            "amount_inr": 1999.0,
            "timestamp": "2027-01-02T10:00:00+05:30",
            "consent": {"trace": True, "share": True, "link": False},
            "trial_amount_inr": 99.0,
            "agreed_amount_inr": 99.0,
            "bill_category": "saas",
            "retry_attempt": 1,
        },
        headers=user_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["decision"] == "recommend_decline"
    assert body["alert_level"] == "high_review"
    assert body["requires_human_approval"] is True
    assert any("trial" in code.lower() for code in body["reason_codes"])


def test_ps2_3am_post_salary_retry_loop(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    resp = client.post(
        "/analyze",
        json={
            "user_id": "u_101",
            "mandate_id": "m_ps2_retry_test",
            "merchant_id": "merch_cineprime",
            "amount_inr": 499.0,
            "timestamp": "2027-01-02T03:15:00+05:30",
            "consent": {"trace": True, "share": True, "link": False},
            "agreed_amount_inr": 499.0,
            "bill_category": "ott",
            "retry_attempt": 4,
            "last_salary_credit_at": "2027-01-02T00:10:00+05:30",
        },
        headers=user_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["decision"] == "recommend_decline"
    assert body["alert_level"] == "high_review"
    assert body["requires_human_approval"] is True
    assert any("salary" in code.lower() for code in body["reason_codes"])


def test_ps2_critical_bills_never_recommend_decline_on_variance(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    for category in ("electricity", "broadband", "sip", "emi"):
        resp = client.post(
            "/analyze",
            json={
                "user_id": "u_101",
                "mandate_id": f"m_crit_{category}",
                "merchant_id": f"merch_{category}",
                "amount_inr": 4500.0,
                "timestamp": "2027-01-03T10:30:00+05:30",
                "consent": {"trace": True, "share": False, "link": False},
                "agreed_amount_inr": 1400.0,
                "bill_category": category,
                "retry_attempt": 1,
            },
            headers=user_headers,
        )
        assert resp.status_code == 200, f"{category}: {resp.text}"
        body = resp.json()
        assert body["decision"] == "hold_for_approval"
        assert body["decision"] != "recommend_decline"
        assert body["requires_human_approval"] is True
        assert body["recovery_ring_eligible"] is False
        assert any(category in item.lower() for item in body["counter_evidence"])


def test_pre_detection_consent_stripping_for_link_scope(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    resp = client.post(
        "/analyze",
        json={
            "user_id": "u_101",
            "mandate_id": "m_link_strip_test",
            "merchant_id": "merch_ring_test",
            "amount_inr": 199.0,
            "agreed_amount_inr": 199.0,
            "timestamp": "2027-01-04T14:20:00Z",
            "consent": {"trace": False, "share": False, "link": False},
            "shared_payees": ["collect-ring-07@upi"],
            "linked_urls": ["https://renew-fast.example/mandate"],
            "related_mandates": ["m_8821"],
        },
        headers=user_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["alert_level"] == "normal"
    assert body["decision"] == "allow"
    assert body["requires_human_approval"] is False
    assert not any("shared downstream" in code.lower() for code in body["reason_codes"])


def test_scenario_b_repeated_calls_do_not_poison_baseline(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    payload = {
        "user_id": "u_101",
        "mandate_id": "m_501",
        "merchant_id": "merch_streamx",
        "amount_inr": 799.0,
        "timestamp": "2027-01-03T18:30:00Z",
        "consent": {"trace": True, "share": False, "link": False},
    }
    for attempt in range(3):
        resp = client.post("/analyze", json=payload, headers=user_headers)
        assert resp.status_code == 200, f"attempt {attempt + 1}: {resp.text}"
        body = resp.json()
        assert body["alert_level"] == "high_review"
        assert body["decision"] == "recommend_decline"
        assert body["risk_score"] >= 0.70
        assert body["requires_human_approval"] is True
        assert any("Amount jump" in code and "199" in code for code in body["reason_codes"])


def test_allow_decision_sets_requires_human_approval_false(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    presets = client.get("/analyze/presets", headers=user_headers).json()
    resp = client.post(
        "/analyze",
        json=presets["A_normal"]["payload"],
        headers=user_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["decision"] == "allow"
    assert body["alert_level"] == "normal"
    assert body["requires_human_approval"] is False