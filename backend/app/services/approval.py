from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    ensure_utc,
    generate_approval_token,
    hash_approval_token,
)
from app.models.entities import AnalysisRecord, ApprovalToken, User
from app.services.audit import append_audit_log


def issue_approval_token(
    db: Session,
    *,
    analysis: AnalysisRecord,
    actor: User,
) -> tuple[str, ApprovalToken]:
    # Only the owner of the analysis, an analyst, or an admin may request approval
    if analysis.user_id != actor.id and actor.role not in {"analyst", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to request approval for this analysis",
        )

    raw_token, token_hash = generate_approval_token()
    expires_at = datetime.now(UTC) + timedelta(
        minutes=settings.approval_token_expire_minutes
    )

    record = ApprovalToken(
        token_hash=token_hash,
        analysis_id=analysis.id,
        issued_to_user_id=actor.id,
        expires_at=expires_at,
    )
    db.add(record)
    db.flush()

    append_audit_log(
        db,
        event_type="APPROVAL_TOKEN_ISSUED",
        actor_id=actor.id,
        actor_role=actor.role,
        resource_type="analysis_record",
        resource_id=analysis.id,
        details={
            "approval_token_id": record.id,
            "expires_at": expires_at.isoformat(),
        },
    )
    return raw_token, record


def consume_approval_token(
    db: Session,
    *,
    raw_token: str,
    analysis_id: str,
    actor: User,
) -> ApprovalToken:
    token_hash = hash_approval_token(raw_token)
    token_row = db.execute(
        select(ApprovalToken).where(ApprovalToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if token_row is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid approval token",
        )

    if token_row.analysis_id != analysis_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approval token does not match this analysis",
        )

    if token_row.issued_to_user_id != actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approval token belongs to a different user",
        )

    if token_row.revoked or token_row.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Approval token has already been used or revoked",
        )

    now = datetime.now(UTC)
    if ensure_utc(token_row.expires_at) < now:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approval token has expired",
        )

    token_row.used_at = now
    db.flush()

    append_audit_log(
        db,
        event_type="APPROVAL_TOKEN_CONSUMED",
        actor_id=actor.id,
        actor_role=actor.role,
        resource_type="analysis_record",
        resource_id=analysis_id,
        details={"approval_token_id": token_row.id},
    )
    return token_row
