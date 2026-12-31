from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.consent import ConsentFlags


class MandateEventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mandate_id: str = Field(min_length=2, max_length=64)
    merchant_id: str = Field(min_length=2, max_length=64)
    merchant_name: str = Field(min_length=1, max_length=128)
    merchant_vpa: str | None = Field(default=None, max_length=128)
    merchant_category: str | None = Field(default=None, max_length=64)
    scenario_tag: str | None = Field(default=None, max_length=32)

    debit_amount: float = Field(gt=0)
    baseline_amount: float | None = Field(default=None, gt=0)
    cadence: str = Field(default="monthly", max_length=32)
    debits_last_24h: int = Field(default=1, ge=0)
    retry_count: int = Field(default=0, ge=0)
    payee_metadata_changed: bool = False
    merchant_verified_benign: bool = False
    prior_user_notice: bool = False

    utr_number: str | None = Field(default=None, max_length=64)
    debit_timestamp: str | None = Field(default=None, max_length=64)
    recent_debits: list[dict[str, Any]] = Field(default_factory=list)
    shared_payees: list[str] = Field(default_factory=list)
    linked_urls: list[str] = Field(default_factory=list)
    related_mandates: list[str] = Field(default_factory=list)


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: MandateEventInput
    consent: ConsentFlags = Field(default_factory=ConsentFlags)


class DetectionOutput(BaseModel):
    engine: str
    risk_score: float = Field(ge=0.0, le=1.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    decision: str  # normal | review | high_priority_review
    restraint_applied: bool
    escalation_recommended: bool
    signals: list[str]
    counter_evidence: list[str]
    missing_data_flags: list[str]
    entity_graph_signals: list[str]
    linked_case_candidates: list[str]
    explanation: str


class ConsentPreview(BaseModel):
    allowed_scopes: list[str]
    denied_scopes: list[str]
    can_escalate: bool
    blocked_reason: str | None = None
    stripped_fields: list[str]


class AnalyzeResponse(BaseModel):
    analysis_id: str
    mandate_id: str
    merchant_id: str
    scenario_tag: str | None
    created_at: str
    detection: DetectionOutput
    consent_preview: ConsentPreview
    requires_human_approval: bool = True
    auto_action_taken: bool = False
