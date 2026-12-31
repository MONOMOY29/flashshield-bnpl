from typing import Any

from pydantic import BaseModel


class AuditLogItem(BaseModel):
    id: int
    event_type: str
    actor_id: str
    actor_role: str
    resource_type: str
    resource_id: str
    details: dict[str, Any]
    created_at: str
    prev_hash: str
    entry_hash: str


class AuditVerifyResponse(BaseModel):
    valid: bool
    checked_entries: int
    tampered_at_id: int | None = None
