import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.entities import AnalysisRecord, User
from app.schemas.analyze import (
    AnalyzeRequest,
    AnalyzeResponse,
    ConsentPreview,
    DetectionOutput,
)
from app.schemas.consent import ConsentFlags
from app.services.audit import append_audit_log
from app.services.consent_gate import build_scoped_context, scope_event_for_detection
from app.services.ml_adapter import run_detection

router = APIRouter(prefix="/analyze", tags=["analyze"])

DEMO_SCENARIO_PRESETS: dict[str, dict[str, Any]] = {
    "A_normal": {
        "label": "A. Normal (199/mo steady -> No alert)",
        "event": {
            "mandate_id": "MND-1001",
            "merchant_id": "MRC-STREAM-01",
            "merchant_name": "StreamBox India",
            "merchant_vpa": "streambox@okaxis",
            "merchant_category": "OTT Subscription",
            "scenario_tag": "A_normal",
            "debit_amount": 199.0,
            "baseline_amount": 199.0,
            "cadence": "monthly",
            "debits_last_24h": 1,
            "retry_count": 0,
            "utr_number": "UTR202701010001",
            "debit_timestamp": "2027-01-01T09:00:00Z",
        },
        "consent": {"trace": False, "share": False, "link": False},
    },
    "B_amount_change": {
        "label": "B. Amount Change (199 -> 799 -> High-priority review)",
        "event": {
            "mandate_id": "MND-1002",
            "merchant_id": "MRC-TRIAL-99",
            "merchant_name": "QuickFit Pro Trial",
            "merchant_vpa": "quickfitpro@ybl",
            "merchant_category": "Fitness App",
            "scenario_tag": "B_amount_change",
            "debit_amount": 799.0,
            "baseline_amount": 199.0,
            "cadence": "monthly",
            "debits_last_24h": 1,
            "retry_count": 0,
            "payee_metadata_changed": True,
            "utr_number": "UTR202701020799",
            "debit_timestamp": "2027-01-02T11:15:00Z",
        },
        "consent": {"trace": True, "share": True, "link": False},
    },
    "C_frequency_shift": {
        "label": "C. Frequency Shift (Burst debits -> Cadence review)",
        "event": {
            "mandate_id": "MND-1003",
            "merchant_id": "MRC-CLOUD-42",
            "merchant_name": "CloudVault Backup",
            "merchant_vpa": "cloudvault@okicici",
            "merchant_category": "Cloud Storage",
            "scenario_tag": "C_frequency_shift",
            "debit_amount": 249.0,
            "baseline_amount": 249.0,
            "cadence": "monthly",
            "debits_last_24h": 4,
            "retry_count": 4,
            "utr_number": "UTR202701030249",
            "debit_timestamp": "2027-01-03T03:40:00Z",
        },
        "consent": {"trace": True, "share": True, "link": False},
    },
    "D_linked_incident": {
        "label": "D. Linked Incident (Shared payee -> Recovery Ring case)",
        "event": {
            "mandate_id": "MND-1004",
            "merchant_id": "MRC-SHELL-77",
            "merchant_name": "EasyRewards Club",
            "merchant_vpa": "easyrewards@paytm",
            "merchant_category": "Rewards Club",
            "scenario_tag": "D_linked_incident",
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
        },
        "consent": {"trace": True, "share": True, "link": True},
    },
    "E_false_positive": {
        "label": "E. False Positive (Benign merchant -> Counter-evidence shown)",
        "event": {
            "mandate_id": "MND-1005",
            "merchant_id": "MRC-BENIGN-12",
            "merchant_name": "EduLearn Annual Pass",
            "merchant_vpa": "edulearn@okhdfcbank",
            "merchant_category": "Education",
            "scenario_tag": "E_false_positive",
            "debit_amount": 599.0,
            "baseline_amount": 199.0,
            "cadence": "monthly",
            "debits_last_24h": 1,
            "retry_count": 0,
            "merchant_verified_benign": True,
            "prior_user_notice": True,
            "utr_number": "UTR202701050599",
            "debit_timestamp": "2027-01-05T08:05:00Z",
        },
        "consent": {"trace": False, "share": False, "link": False},
    },
}


def _to_analyze_response(record: AnalysisRecord) -> AnalyzeResponse:
    raw_event = json.loads(record.raw_event_json)
    analysis_dict = json.loads(record.analysis_result_json)
    detection = DetectionOutput(**analysis_dict)
    consent = ConsentFlags(
        trace=record.consent_trace,
        share=record.consent_share,
        link=record.consent_link,
    )
    gate = build_scoped_context(
        consent=consent,
        raw_event=raw_event,
        analysis_result=analysis_dict,
    )
    return AnalyzeResponse(
        analysis_id=record.id,
        mandate_id=record.mandate_id,
        merchant_id=record.merchant_id,
        scenario_tag=record.scenario_tag,
        created_at=record.created_at.isoformat(),
        detection=detection,
        consent_preview=ConsentPreview(
            allowed_scopes=gate.allowed_scopes,
            denied_scopes=gate.denied_scopes,
            can_escalate=gate.can_escalate,
            blocked_reason=gate.blocked_reason,
            stripped_fields=gate.stripped_fields,
        ),
    )


@router.get("/presets")
def get_demo_presets(
    _current_user: User = Depends(get_current_user),
) -> dict[str, dict[str, Any]]:
    return DEMO_SCENARIO_PRESETS


@router.post("", response_model=AnalyzeResponse, status_code=status.HTTP_201_CREATED)
def analyze_mandate_event(
    payload: AnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    # Enforce trace/link consent boundaries BEFORE running detection
    scoped_event = scope_event_for_detection(payload.event, payload.consent)
    detection = run_detection(scoped_event)
    raw_event_dict = payload.event.model_dump()
    detection_dict = detection.model_dump()

    record = AnalysisRecord(
        user_id=current_user.id,
        mandate_id=payload.event.mandate_id,
        merchant_id=payload.event.merchant_id,
        scenario_tag=payload.event.scenario_tag,
        consent_trace=payload.consent.trace,
        consent_share=payload.consent.share,
        consent_link=payload.consent.link,
        risk_score=detection.risk_score,
        confidence_score=detection.confidence_score,
        decision=detection.decision,
        raw_event_json=json.dumps(raw_event_dict, sort_keys=True),
        analysis_result_json=json.dumps(detection_dict, sort_keys=True),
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
            "mandate_id": record.mandate_id,
            "merchant_id": record.merchant_id,
            "scenario_tag": record.scenario_tag,
            "decision": record.decision,
            "risk_score": record.risk_score,
            "consent": payload.consent.model_dump(),
            "engine": detection.engine,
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
