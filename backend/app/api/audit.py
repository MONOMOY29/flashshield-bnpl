import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import AuditLog, User
from app.schemas.audit import AuditLogItem, AuditVerifyResponse
from app.services.audit import verify_audit_chain

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs", response_model=list[AuditLogItem])
def list_audit_logs(
    event_type: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    _current_user: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
) -> list[AuditLogItem]:
    stmt = select(AuditLog).order_by(desc(AuditLog.id))
    if event_type:
        stmt = stmt.where(AuditLog.event_type == event_type)
    rows = db.execute(stmt.limit(limit)).scalars().all()
    return [
        AuditLogItem(
            id=row.id,
            event_type=row.event_type,
            actor_id=row.actor_id,
            actor_role=row.actor_role,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            details=json.loads(row.details_json),
            created_at=row.created_at,
            prev_hash=row.prev_hash,
            entry_hash=row.entry_hash,
        )
        for row in rows
    ]


@router.get("/verify", response_model=AuditVerifyResponse)
def verify_audit_log_integrity(
    _current_user: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
) -> AuditVerifyResponse:
    valid, count_or_bad_id = verify_audit_chain(db)
    if valid:
        return AuditVerifyResponse(
            valid=True,
            checked_entries=count_or_bad_id,
            tampered_at_id=None,
        )
    return AuditVerifyResponse(
        valid=False,
        checked_entries=0,
        tampered_at_id=count_or_bad_id,
    )
