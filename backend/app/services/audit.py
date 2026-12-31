import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.entities import AuditLog

GENESIS_HASH = "0" * 64


def _compute_entry_hash(
    prev_hash: str,
    event_type: str,
    actor_id: str,
    actor_role: str,
    resource_type: str,
    resource_id: str,
    details_json: str,
    created_at: str,
) -> str:
    payload = f"{prev_hash}|{event_type}|{actor_id}|{actor_role}|{resource_type}|{resource_id}|{details_json}|{created_at}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_audit_log(
    db: Session,
    *,
    event_type: str,
    actor_id: str,
    actor_role: str,
    resource_type: str,
    resource_id: str,
    details: dict[str, Any],
) -> AuditLog:
    latest = db.execute(select(AuditLog).order_by(desc(AuditLog.id)).limit(1)).scalar_one_or_none()
    prev_hash = latest.entry_hash if latest else GENESIS_HASH

    created_at = datetime.now(UTC).isoformat()
    details_json = json.dumps(details, sort_keys=True, separators=(",", ":"))
    entry_hash = _compute_entry_hash(
        prev_hash=prev_hash,
        event_type=event_type,
        actor_id=actor_id,
        actor_role=actor_role,
        resource_type=resource_type,
        resource_id=resource_id,
        details_json=details_json,
        created_at=created_at,
    )

    log_entry = AuditLog(
        event_type=event_type,
        actor_id=actor_id,
        actor_role=actor_role,
        resource_type=resource_type,
        resource_id=resource_id,
        details_json=details_json,
        created_at=created_at,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
    )
    db.add(log_entry)
    db.flush()
    return log_entry


def verify_audit_chain(db: Session) -> tuple[bool, int]:
    entries = db.execute(select(AuditLog).order_by(AuditLog.id.asc())).scalars().all()
    expected_prev = GENESIS_HASH

    for entry in entries:
        if entry.prev_hash != expected_prev:
            return False, entry.id
        recomputed = _compute_entry_hash(
            prev_hash=entry.prev_hash,
            event_type=entry.event_type,
            actor_id=entry.actor_id,
            actor_role=entry.actor_role,
            resource_type=entry.resource_type,
            resource_id=entry.resource_id,
            details_json=entry.details_json,
            created_at=entry.created_at,
        )
        if recomputed != entry.entry_hash:
            return False, entry.id
        expected_prev = entry.entry_hash

    return True, len(entries)
