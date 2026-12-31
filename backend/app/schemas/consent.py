from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ConsentFlags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace: bool = Field(
        default=False,
        description="Allow UTR verification and FIFO debit trace fields.",
    )
    share: bool = Field(
        default=False,
        description="Allow sharing scoped mandate & merchant context with Recovery Ring.",
    )
    link: bool = Field(
        default=False,
        description="Allow cross-case linking via shared payees, URLs, and entity graph.",
    )


class ConsentGateResult(BaseModel):
    allowed_scopes: list[str]
    denied_scopes: list[str]
    can_escalate: bool
    blocked_reason: str | None = None
    stripped_fields: list[str]
    scoped_payload: dict[str, Any]
