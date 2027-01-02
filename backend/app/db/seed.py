import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.entities import AnalysisRecord, User

SEEDED_BASELINES: tuple[tuple[str, str, str, float, str], ...] = (
    ("m_501", "merch_streamx", "StreamX Media", 199.0, "ott"),
    ("m_502", "merch_cloudvault", "CloudVault Backup", 199.0, "saas"),
)

SEEDED_TIMESTAMPS: tuple[datetime, ...] = (
    datetime(2026, 10, 3, 18, 30, tzinfo=UTC),
    datetime(2026, 11, 3, 18, 30, tzinfo=UTC),
    datetime(2026, 12, 3, 18, 30, tzinfo=UTC),
)


def seed_demo_users(db: Session) -> None:
    configured_users = [
        ("demo_user", settings.demo_user_password, "user"),
        ("demo_analyst", settings.demo_analyst_password, "analyst"),
        ("demo_admin", settings.demo_admin_password, "admin"),
    ]

    created_any = False
    for username, password, role in configured_users:
        if not password:
            continue
        exists = db.execute(
            select(User).where(User.username == username)
        ).scalar_one_or_none()
        if exists is None:
            db.add(
                User(
                    username=username,
                    hashed_password=hash_password(password),
                    role=role,
                )
            )
            created_any = True

    if created_any:
        db.commit()


def seed_demo_baseline_history(db: Session) -> None:
    """Seed clean monthly INR 199 baseline records for demo mandates (idempotent)."""
    demo_users = (
        db.execute(
            select(User).where(
                User.username.in_(("demo_user", "demo_analyst", "demo_admin"))
            )
        )
        .scalars()
        .all()
    )

    created_any = False
    for user in demo_users:
        for mandate_id, merchant_id, merchant_name, amount_inr, category in SEEDED_BASELINES:
            existing = db.execute(
                select(AnalysisRecord.id)
                .where(
                    AnalysisRecord.user_id == user.id,
                    AnalysisRecord.mandate_id == mandate_id,
                    AnalysisRecord.scenario_tag == "seed_baseline",
                )
                .limit(1)
            ).scalar_one_or_none()
            if existing is not None:
                continue

            for ts in SEEDED_TIMESTAMPS:
                ts_iso = ts.isoformat().replace("+00:00", "Z")
                raw_event = {
                    "user_id": "u_101",
                    "mandate_id": mandate_id,
                    "merchant_id": merchant_id,
                    "merchant_name": merchant_name,
                    "amount_inr": amount_inr,
                    "agreed_amount_inr": amount_inr,
                    "baseline_amount": amount_inr,
                    "bill_category": category,
                    "retry_attempt": 1,
                    "timestamp": ts_iso,
                    "scenario_tag": "seed_baseline",
                }
                analysis_result = {
                    "engine": "seed_baseline_v1",
                    "alert_level": "normal",
                    "decision": "allow",
                    "risk_score": 0.08,
                    "confidence": 0.92,
                    "reason_codes": [],
                    "counter_evidence": [
                        "Historical settled recurring debit matching mandate baseline"
                    ],
                    "suggested_action": (
                        "Allow authorization; debit matches recurring mandate baseline"
                    ),
                    "requires_human_approval": False,
                    "recovery_ring_eligible": False,
                    "restraint_applied": False,
                    "entity_graph_signals": [],
                    "linked_case_candidates": [],
                }
                db.add(
                    AnalysisRecord(
                        user_id=user.id,
                        mandate_id=mandate_id,
                        merchant_id=merchant_id,
                        scenario_tag="seed_baseline",
                        consent_trace=True,
                        consent_share=False,
                        consent_link=False,
                        risk_score=0.08,
                        confidence_score=0.92,
                        decision="allow",
                        raw_event_json=json.dumps(raw_event, sort_keys=True),
                        analysis_result_json=json.dumps(analysis_result, sort_keys=True),
                        created_at=ts,
                    )
                )
                created_any = True

    if created_any:
        db.commit()