import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.entities import AnalysisRecord, User
from app.schemas.analyze import AnalyzeRequest, AnalyzeResponse
from app.services.audit import append_audit_log
from app.services.ml_adapter import run_detection

router = APIRouter(prefix="/analyze", tags=["analyze"])

DEMO_SCENARIO_PRESETS: dict[str, dict[str, Any]] = {
    "A_normal": {
        "label": "A. Normal (199/mo steady -> No alert)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_501",
            "merchant_id": "merch_streambox",
            "amount_inr": 199.0,
            "timestamp": "2027-01-01T09:00:00Z",
            "consent": {"trace": False, "share": False, "link": False},
            "merchant_name": "StreamBox India",
            "merchant_vpa": "streambox@okaxis",
            "scenario_tag": "A_normal",
            "baseline_amount": 199.0,
            "utr_number": "UTR202701010001",
        },
    },
    "B_amount_change": {
        "label": "B. Amount Change (199 -> 799 -> High-priority review)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_502",
            "merchant_id": "merch_quickfit",
            "amount_inr": 799.0,
            "timestamp": "2027-01-02T11:15:00Z",
            "consent": {"trace": True, "share": True, "link": False},
            "merchant_name": "QuickFit Pro Trial",
            "merchant_vpa": "quickfitpro@ybl",
            "scenario_tag": "B_amount_change",
            "baseline_amount": 199.0,
            "payee_metadata_changed": True,
            "utr_number": "UTR202701020799",
        },
    },
    "C_frequency_shift": {
        "label": "C. Frequency Shift (Burst debits -> Cadence review)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_503",
            "merchant_id": "merch_cloudvault",
            "amount_inr": 249.0,
            "timestamp": "2027-01-03T03:40:00Z",
            "consent": {"trace": True, "share": True, "link": False},
            "merchant_name": "CloudVault Backup",
            "merchant_vpa": "cloudvault@okicici",
            "scenario_tag": "C_frequency_shift",
            "baseline_amount": 249.0,
            "debits_last_24h": 4,
            "retry_count": 4,
            "utr_number": "UTR202701030249",
        },
    },
    "D_linked_incident": {
        "label": "D. Linked Incident (Shared payee -> Recovery Ring case)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_504",
            "merchant_id": "merch_easyrewards",
            "amount_inr": 999.0,
            "timestamp": "2027-01-04T14:20:00Z",
            "consent": {"trace": True, "share": True, "link": True},
            "merchant_name": "EasyRewards Club",
            "merchant_vpa": "easyrewards@paytm",
            "scenario_tag": "D_linked_incident",
            "baseline_amount": 199.0,
            "debits_last_24h": 2,
            "retry_count": 1,
            "utr_number": "UTR202701040999",
            "shared_payees": ["collect-ring-07@upi"],
            "linked_urls": ["https://renew-fast.example/mandate"],
            "related_mandates": ["m_8821", "m_8840"],
        },
    },
    "E_false_positive": {
        "label": "E. False Positive (Benign merchant -> Counter-evidence shown)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_505",
            "merchant_id": "merch_edulearn",
            "amount_inr": 599.0,
            "timestamp": "2027-01-05T08:05:00Z",
            "consent": {"trace": False, "share": False, "link": False},
            "merchant_name": "EduLearn Annual Pass",
            "merchant_vpa": "edulearn@okhdfcbank",
            "scenario_tag": "E_false_positive",
            "baseline_amount": 199.0,
            "merchant_verified_benign": True,
            "prior_user_notice": True,
            "utr_number": "UTR202701050599",
        },
    },
}


def _to_analyze_response(record: AnalysisRecord) -> AnalyzeResponse:
    result = json.loads(record.analysis_result_json)
    return AnalyzeResponse(
        alert_level=result["alert_level"],
        risk_score=result["risk_score"],
        confidence=result["confidence"],
        reason_codes=result["reason_codes"],
        counter_evidence=result["counter_evidence"],
        suggested_action=result["suggested_action"],
        requires_human_approval=True,
        recovery_ring_eligible=bool(result["recovery_ring_eligible"]),
        analysis_id=record.id,
        engine=result.get("engine", "backend_fallback_rules_v1"),
        created_at=record.created_at.isoformat(),
    )


def _load_mandate_history(
    db: Session,
    *,
    mandate_id: str,
    owner_user_id: str,
) -> list[dict[str, Any]]:
    prior_rows = (
        db.execute(
            select(AnalysisRecord)
            .where(
                AnalysisRecord.mandate_id == mandate_id,
                AnalysisRecord.user_id == owner_user_id,
            )
            .order_by(asc(AnalysisRecord.created_at))
            .limit(50)
        )
        .scalars()
        .all()
    )
    return [json.loads(row.raw_event_json) for row in prior_rows]


@router.get("/presets")
def get_demo_presets(
    _current_user: User = Depends(get_current_user),
) -> dict[str, dict[str, Any]]:
    return DEMO_SCENARIO_PRESETS


@router.post("", response_model=AnalyzeResponse, status_code=status.HTTP_200_OK)
def analyze_mandate_event(
    payload: AnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    raw_event = payload.model_dump(exclude={"consent"})
    history = _load_mandate_history(
        db,
        mandate_id=payload.mandate_id,
        owner_user_id=current_user.id,
    )
    detection = run_detection(raw_event, history)

    record = AnalysisRecord(
        user_id=current_user.id,
        mandate_id=payload.mandate_id,
        merchant_id=payload.merchant_id,
        scenario_tag=payload.scenario_tag,
        consent_trace=payload.consent.trace,
        consent_share=payload.consent.share,
        consent_link=payload.consent.link,
        risk_score=detection["risk_score"],
        confidence_score=detection["confidence"],
        decision=detection["alert_level"],
        raw_event_json=json.dumps(raw_event, sort_keys=True),
        analysis_result_json=json.dumps(detection, sort_keys=True),
    )
    db.add(record)
    db.flush()

    append_audit_log(
        db,
        event_type="ANALYSIS_CREATED",
        actor_id=current_user.id,
        actor_role=current_user.role,
        resource_type="analysis_record",
        resource_id=record.id,
        details={
            "subject_user_id": payload.user_id,
            "mandate_id": record.mandate_id,
            "merchant_id": record.merchant_id,
            "alert_level": detection["alert_level"],
            "risk_score": detection["risk_score"],
            "consent": payload.consent.model_dump(),
            "engine": detection["engine"],
        },
    )
    db.commit()
    db.refresh(record)
    return _to_analyze_response(record)


@router.get("", response_model=list[AnalyzeResponse])
def list_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AnalyzeResponse]:
    stmt = select(AnalysisRecord).order_by(desc(AnalysisRecord.created_at))
    if current_user.role not in {"analyst", "admin"}:
        stmt = stmt.where(AnalysisRecord.user_id == current_user.id)
    records = db.execute(stmt.limit(50)).scalars().all()
    return [_to_analyze_response(rec) for rec in records]


@router.get("/{analysis_id}", response_model=AnalyzeResponse)
def get_analysis(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    record = db.execute(
        select(AnalysisRecord).where(AnalysisRecord.id == analysis_id)
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found",
        )
    if record.user_id != current_user.id and current_user.role not in {"analyst", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this analysis",
        )
    return _to_analyze_response(record)
