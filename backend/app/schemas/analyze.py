from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.consent import ConsentFlags

AlertLevel = Literal["normal", "review", "high_review"]
Decision = Literal["allow", "hold_for_approval", "recommend_decline"]
BillCategory = Literal[
    "ott",
    "saas",
    "gym",
    "electricity",
    "broadband",
    "sip",
    "emi",
    "other",
]


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Core contract.md fields
    user_id: str = Field(min_length=1, max_length=64)
    mandate_id: str = Field(min_length=1, max_length=64)
    merchant_id: str = Field(min_length=1, max_length=64)
    amount_inr: float = Field(gt=0)
    timestamp: str = Field(min_length=1, max_length=64)
    consent: ConsentFlags = Field(default_factory=ConsentFlags)

    # Optional PS 2 authorization-time fields
    trial_amount_inr: float | None = Field(default=None, gt=0)
    agreed_amount_inr: float | None = Field(default=None, gt=0)
    bill_category: BillCategory = "other"
    retry_attempt: int = Field(default=1, ge=1)
    last_salary_credit_at: str | None = Field(default=None, max_length=64)

    # Optional enrichment fields (used by presets / extended telemetry)
    merchant_name: str | None = Field(default=None, max_length=128)
    merchant_vpa: str | None = Field(default=None, max_length=128)
    merchant_category: str | None = Field(default=None, max_length=64)
    scenario_tag: str | None = Field(default=None, max_length=32)
    baseline_amount: float | None = Field(default=None, gt=0)
    cadence: str = Field(default="monthly", max_length=32)
    debits_last_24h: int | None = Field(default=None, ge=0)
    retry_count: int = Field(default=0, ge=0)
    payee_metadata_changed: bool = False
    merchant_verified_benign: bool = False
    prior_user_notice: bool = False
    utr_number: str | None = Field(default=None, max_length=64)
    shared_payees: list[str] = Field(default_factory=list)
    linked_urls: list[str] = Field(default_factory=list)
    related_mandates: list[str] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    # Exact contract.md response fields
    alert_level: AlertLevel
    decision: Decision
    risk_score: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    reason_codes: list[str]
    counter_evidence: list[str]
    suggested_action: str
    requires_human_approval: bool = True
    recovery_ring_eligible: bool

    # Additive backend metadata for escalation & audit linking
    analysis_id: str
    engine: str
    created_at: str