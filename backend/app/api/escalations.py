import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.entities import AnalysisRecord, EscalationCase, User
from app.schemas.auth import ApprovalTokenResponse
from app.schemas.consent import ConsentFlags
from app.schemas.escalation import (
    EscalateRequest,
    EscalationResponse,
    RecoveryRingResult,
)
from app.services.approval import consume_approval_token, issue_approval_token
from app.services.audit import append_audit_log
from app.services.consent_gate import enforce_escalation_consent
from app.services.recovery_bridge import dispatch_to_recovery_ring

router = APIRouter(prefix="/escalations", tags=["escalations"])


def _get_authorized_analysis(
    db: Session,
    *,
    analysis_id: str,
    actor: User,
) -> AnalysisRecord:
    record = db.execute(
        select(AnalysisRecord).where(AnalysisRecord.id == analysis_id)
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found",
        )
    if record.user_id != actor.id and actor.role not in {"analyst", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this analysis",
        )
    return record


@router.post(
    "/request-approval/{analysis_id}",
    response_model=ApprovalTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def request_escalation_approval(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApprovalTokenResponse:
    analysis = _get_authorized_analysis(db, analysis_id=analysis_id, actor=current_user)
    raw_token, token_row = issue_approval_token(db, analysis=analysis, actor=current_user)
    db.commit()
    return ApprovalTokenResponse(
        approval_token=raw_token,
        analysis_id=analysis.id,
        expires_at=token_row.expires_at.isoformat(),
    )


@router.post("", response_model=EscalationResponse, status_code=status.HTTP_201_CREATED)
def create_escalation(
    payload: EscalateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EscalationResponse:
    analysis = _get_authorized_analysis(
        db,
        analysis_id=payload.analysis_id,
        actor=current_user,
    )

    existing_case = db.execute(
        select(EscalationCase).where(EscalationCase.analysis_id == analysis.id)
    ).scalar_one_or_none()
    if existing_case is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Analysis already escalated as case {existing_case.recovery_case_ref}",
        )

    effective_consent = payload.consent_override or ConsentFlags(
        trace=analysis.consent_trace,
        share=analysis.consent_share,
        link=analysis.consent_link,
    )

    raw_event = json.loads(analysis.raw_event_json)
    analysis_result = json.loads(analysis.analysis_result_json)

    # 1. Server-side Consent Gate (logs CONSENT_DENIED and raises 403 if share=False)
    gate_result = enforce_escalation_consent(
        db,
        consent=effective_consent,
        raw_event=raw_event,
        analysis_result=analysis_result,
        actor_id=current_user.id,
        actor_role=current_user.role,
        analysis_id=analysis.id,
    )

    # 2. Explicit Human Approval (consumes single-use server-issued token)
    token_row = consume_approval_token(
        db,
        raw_token=payload.approval_token,
        analysis_id=analysis.id,
        actor=current_user,
    )

    # 3. Dispatch ONLY consent-scoped payload to Recovery Ring Bridge
    rr_result = dispatch_to_recovery_ring(
        scoped_payload=gate_result.scoped_payload,
        analysis_id=analysis.id,
        intake_language=payload.intake_language,
        reviewer_note=payload.reviewer_note,
    )

    stored_envelope = {
        "allowed_scopes": gate_result.allowed_scopes,
        "denied_scopes": gate_result.denied_scopes,
        "stripped_fields": gate_result.stripped_fields,
        "scoped_payload": gate_result.scoped_payload,
        "recovery_ring": rr_result.model_dump(),
    }

    escalation = EscalationCase(
        analysis_id=analysis.id,
        approval_token_id=token_row.id,
        approved_by_user_id=current_user.id,
        scoped_payload_json=json.dumps(stored_envelope, sort_keys=True),
        recovery_case_ref=rr_result.recovery_case_ref,
        status="escalated",
    )
    db.add(escalation)
    db.flush()

    append_audit_log(
        db,
        event_type="ESCALATION_CREATED",
        actor_id=current_user.id,
        actor_role=current_user.role,
        resource_type="escalation_case",
        resource_id=escalation.id,
        details={
            "analysis_id": analysis.id,
            "recovery_case_ref": rr_result.recovery_case_ref,
            "bridge_mode": rr_result.bridge_mode,
            "allowed_scopes": gate_result.allowed_scopes,
            "recoverability_rank": rr_result.recoverability_rank,
        },
    )
    db.commit()
    db.refresh(escalation)

    return EscalationResponse(
        escalation_id=escalation.id,
        analysis_id=escalation.analysis_id,
        recovery_case_ref=escalation.recovery_case_ref,
        status=escalation.status,
        approved_by_user_id=escalation.approved_by_user_id,
        allowed_scopes=gate_result.allowed_scopes,
        denied_scopes=gate_result.denied_scopes,
        stripped_fields=gate_result.stripped_fields,
        scoped_payload=gate_result.scoped_payload,
        recovery_ring=rr_result,
        created_at=escalation.created_at.isoformat(),
    )


def _to_escalation_response(case: EscalationCase) -> EscalationResponse:
    envelope = json.loads(case.scoped_payload_json)
    return EscalationResponse(
        escalation_id=case.id,
        analysis_id=case.analysis_id,
        recovery_case_ref=case.recovery_case_ref,
        status=case.status,
        approved_by_user_id=case.approved_by_user_id,
        allowed_scopes=envelope["allowed_scopes"],
        denied_scopes=envelope["denied_scopes"],
        stripped_fields=envelope["stripped_fields"],
        scoped_payload=envelope["scoped_payload"],
        recovery_ring=RecoveryRingResult(**envelope["recovery_ring"]),
        created_at=case.created_at.isoformat(),
    )


@router.get("", response_model=list[EscalationResponse])
def list_escalations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EscalationResponse]:
    stmt = select(EscalationCase).order_by(desc(EscalationCase.created_at))
    if current_user.role not in {"analyst", "admin"}:
        stmt = stmt.where(EscalationCase.approved_by_user_id == current_user.id)
    cases = db.execute(stmt.limit(50)).scalars().all()
    return [_to_escalation_response(c) for c in cases]


@router.get("/{escalation_id}", response_model=EscalationResponse)
def get_escalation(
    escalation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EscalationResponse:
    case = db.execute(
        select(EscalationCase).where(EscalationCase.id == escalation_id)
    ).scalar_one_or_none()
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation case not found",
        )
    if case.approved_by_user_id != current_user.id and current_user.role not in {
        "analyst",
        "admin",
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this escalation case",
        )
    return _to_escalation_response(case)
