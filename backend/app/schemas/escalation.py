from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.consent import ConsentFlags


class EscalateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_id: str = Field(min_length=1, max_length=64)
    approval_token: str = Field(min_length=10, max_length=256)
    consent_override: ConsentFlags | None = Field(
        default=None,
        description="Optional explicit consent flags confirmed at escalation time.",
    )
    intake_language: str = Field(
        default="en",
        pattern=r"^(en|hi|bn|ta|te|mr)$",
        description="Multilingual intake code forwarded to Recovery Ring.",
    )
    reviewer_note: str | None = Field(default=None, max_length=500)


class RecoveryRingResult(BaseModel):
    bridge_mode: str
    recovery_case_ref: str
    intake_language: str
    utr_check: dict[str, Any]
    fifo_trace: dict[str, Any]
    recoverability_rank: str
    evidence_packet: dict[str, Any]
    guardrail_notice: str


class EscalationResponse(BaseModel):
    escalation_id: str
    analysis_id: str
    recovery_case_ref: str
    status: str
    approved_by_user_id: str
    allowed_scopes: list[str]
    denied_scopes: list[str]
    stripped_fields: list[str]
    scoped_payload: dict[str, Any]
    recovery_ring: RecoveryRingResult
    created_at: str
