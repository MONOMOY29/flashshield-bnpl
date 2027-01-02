import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.entities import AnalysisRecord, User
from app.schemas.analyze import AnalyzeRequest, AnalyzeResponse
from app.schemas.consent import ConsentFlags
from app.services.audit import append_audit_log
from app.services.ml_adapter import run_detection

router = APIRouter(prefix="/analyze", tags=["analyze"])

DEMO_SCENARIO_PRESETS: dict[str, dict[str, Any]] = {
    "A_normal": {
        "label": "A. Normal (INR 199/mo steady -> Allow)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_501",
            "merchant_id": "merch_streambox",
            "amount_inr": 199.0,
            "timestamp": "2027-01-01T09:00:00Z",
            "consent": {"trace": False, "share": False, "link": False},
            "agreed_amount_inr": 199.0,
            "bill_category": "ott",
            "retry_attempt": 1,
            "merchant_name": "StreamBox India",
            "merchant_vpa": "streambox@okaxis",
            "scenario_tag": "A_normal",
            "baseline_amount": 199.0,
            "utr_number": "UTR202701010001",
        },
    },
    "B_amount_change": {
        "label": "B. Amount Change (INR 199 -> 799 -> Recommend decline)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_502",
            "merchant_id": "merch_quickfit",
            "amount_inr": 799.0,
            "timestamp": "2027-01-02T11:15:00Z",
            "consent": {"trace": True, "share": True, "link": False},
            "agreed_amount_inr": 199.0,
            "bill_category": "saas",
            "retry_attempt": 1,
            "merchant_name": "QuickFit Pro Trial",
            "merchant_vpa": "quickfitpro@ybl",
            "scenario_tag": "B_amount_change",
            "baseline_amount": 199.0,
            "payee_metadata_changed": True,
            "utr_number": "UTR202701020799",
        },
    },
    "C_frequency_shift": {
        "label": "C. Frequency Shift (Burst debits -> High review)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_503",
            "merchant_id": "merch_cloudvault",
            "amount_inr": 249.0,
            "timestamp": "2027-01-03T03:40:00Z",
            "consent": {"trace": True, "share": True, "link": False},
            "agreed_amount_inr": 249.0,
            "bill_category": "saas",
            "retry_attempt": 4,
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
            "agreed_amount_inr": 199.0,
            "bill_category": "other",
            "retry_attempt": 2,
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
        "label": "E. False Positive (Benign merchant -> Hold for approval)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_505",
            "merchant_id": "merch_edulearn",
            "amount_inr": 599.0,
            "timestamp": "2027-01-05T08:05:00Z",
            "consent": {"trace": False, "share": False, "link": False},
            "agreed_amount_inr": 199.0,
            "bill_category": "other",
            "retry_attempt": 1,
            "merchant_name": "EduLearn Annual Pass",
            "merchant_vpa": "edulearn@okhdfcbank",
            "scenario_tag": "E_false_positive",
            "baseline_amount": 199.0,
            "merchant_verified_benign": True,
            "prior_user_notice": True,
            "utr_number": "UTR202701050599",
        },
    },
    "PS2_trial_jump": {
        "label": "PS2. Trial-to-Paid Jump (INR 99 -> 1,999 -> Recommend decline)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_ps2_trial",
            "merchant_id": "merch_fitpulse_saas",
            "amount_inr": 1999.0,
            "timestamp": "2027-01-02T10:00:00+05:30",
            "consent": {"trace": True, "share": True, "link": False},
            "trial_amount_inr": 99.0,
            "agreed_amount_inr": 99.0,
            "bill_category": "saas",
            "retry_attempt": 1,
            "merchant_name": "FitPulse Pro Trial",
            "merchant_vpa": "fitpulse@ybl",
            "scenario_tag": "PS2_trial_jump",
            "utr_number": "UTR202701021999",
        },
    },
    "PS2_3am_salary_retry": {
        "label": "PS2. 3 AM Post-Salary Retry Loop -> Recommend decline",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_ps2_retry",
            "merchant_id": "merch_cineprime",
            "amount_inr": 499.0,
            "timestamp": "2027-01-02T03:15:00+05:30",
            "consent": {"trace": True, "share": True, "link": False},
            "agreed_amount_inr": 499.0,
            "bill_category": "ott",
            "retry_attempt": 4,
            "last_salary_credit_at": "2027-01-02T00:10:00+05:30",
            "merchant_name": "CinePrime AutoRenew",
            "merchant_vpa": "cineprime@okicici",
            "scenario_tag": "PS2_3am_salary_retry",
            "utr_number": "UTR202701020315",
        },
    },
    "PS2_critical_electricity": {
        "label": "PS2. Higher Summer Electricity Bill -> Hold for approval (Never decline)",
        "payload": {
            "user_id": "u_101",
            "mandate_id": "m_ps2_elec",
            "merchant_id": "merch_wbsetcl_power",
            "amount_inr": 3600.0,
            "timestamp": "2027-01-03T10:30:00+05:30",
            "consent": {"trace": True, "share": False, "link": False},
            "agreed_amount_inr": 1400.0,
            "bill_category": "electricity",
            "retry_attempt": 1,
            "merchant_name": "State Electricity Board",
            "merchant_vpa": "electricity@sbi",
            "scenario_tag": "PS2_critical_electricity",
            "utr_number": "UTR202701033600",
        },
    },
}


def _scope_event_for_detection(
    raw_event: dict[str, Any],
    consent: ConsentFlags,
) -> dict[str, Any]:
    """Strip unconsented link/trace fields BEFORE invoking detection."""
    scoped = dict(raw_event)
    if not consent.link:
        scoped["shared_payees"] = []
        scoped["linked_urls"] = []
        scoped["related_mandates"] = []
    if not consent.trace:
        scoped["utr_number"] = None
    return scoped


def _to_analyze_response(record: AnalysisRecord) -> AnalyzeResponse:
    result = json.loads(record.analysis_result_json)
    decision = result.get("decision", "hold_for_approval")
    requires_human_approval = (
        False
        if decision == "allow"
        else bool(result.get("requires_human_approval", True))
    )
    return AnalyzeResponse(
        alert_level=result["alert_level"],
        decision=decision,
        risk_score=result["risk_score"],
        confidence=result["confidence"],
        reason_codes=result["reason_codes"],
        counter_evidence=result["counter_evidence"],
        suggested_action=result["suggested_action"],
        requires_human_approval=requires_human_approval,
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
    """Load only clean/approved historical debits so flagged anomalies cannot poison baselines."""
    prior_rows = (
        db.execute(
            select(AnalysisRecord)
            .where(
                AnalysisRecord.mandate_id == mandate_id,
                AnalysisRecord.user_id == owner_user_id,
                AnalysisRecord.decision.in_(("allow", "normal")),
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
    scoped_event = _scope_event_for_detection(raw_event, payload.consent)
    history = (
        _load_mandate_history(
            db,
            mandate_id=payload.mandate_id,
            owner_user_id=current_user.id,
        )
        if payload.consent.trace
        else []
    )
    detection = run_detection(scoped_event, history)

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
        decision=detection["decision"],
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
            "decision": detection["decision"],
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