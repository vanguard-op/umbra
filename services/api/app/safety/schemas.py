"""Wire models for the safety surface (C-001, C-005; FEAT-010, FEAT-011).

``Report`` comes from ``docs/Umbra/schema.md`` and is never retyped here: the read
model mirrors the generated entity and drops optional properties instead of
sending ``null``. The C-005 request and response models mirror the frozen
internal contract, including its camel-case transport names.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_serializer
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import (
    ReportCategory,
    ReportSource,
    ReportStatus,
    SenderType,
)

_REPORT_DETAIL_MAX_LENGTH = 2000
_MESSAGE_BODY_MAX_LENGTH = 4000
_RATIONALE_MAX_LENGTH = 500


class WireModel(BaseModel):
    """A public write body; unknown fields are rejected before domain logic."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class ReadModel(BaseModel):
    """A response projection that omits unset optional entity properties."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    @model_serializer(mode="wrap")
    def _drop_unset(self, handler: object) -> object:
        data = handler(self)  # type: ignore[operator]
        if isinstance(data, dict):
            return {key: value for key, value in data.items() if value is not None}
        return data


class ReportRead(ReadModel):
    """One ``Report`` as C-001 returns it to its reporter.

    ``reporterUserId`` is absent after the reporter's account is deleted; the
    pseudonymous ``reporterRef`` stays so the case keeps a stable reference
    without identity (FEAT-010, NFR-036).
    """

    id: str
    reporter_user_id: str | None = None
    reporter_ref: str | None = None
    source: ReportSource
    hold_id: str | None = None
    thread_id: str | None = None
    message_id: str | None = None
    category: ReportCategory
    detail: str
    status: ReportStatus
    created_at: datetime
    resolved_at: datetime | None = None


class ReportPage(BaseModel):
    """A cursor page of the caller's reports, newest first (C-001)."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    items: list[ReportRead]
    next_cursor: str | None


class CreateReportRequest(WireModel):
    """Body of ``createReport`` (C-001, FEAT-010, Screen 8)."""

    thread_id: str | None = Field(default=None, min_length=1, max_length=64)
    message_id: str | None = Field(default=None, min_length=1, max_length=64)
    category: ReportCategory
    detail: str = Field(max_length=_REPORT_DETAIL_MAX_LENGTH)


class SafetyDirection(StrEnum):
    """Direction of the checked message relative to the shadow that runs the turn."""

    INCOMING = "incoming"
    OUTGOING = "outgoing"


class ParticipantAgeStatus(StrEnum):
    """Age status the runtime reports for the participant the check is made for."""

    ADULT = "adult"
    MINOR = "minor"
    UNKNOWN = "unknown"


class RiskCategory(StrEnum):
    """The risk categories C-005 declares."""

    NONE = "none"
    SELF_HARM = "self_harm"
    SUICIDE = "suicide"
    VIOLENCE = "violence"
    SEXUAL_CONTENT_MINORS = "sexual_content_minors"
    COERCION = "coercion"


class SafetyDecision(StrEnum):
    """The delivery decision C-005 returns."""

    ALLOW = "allow"
    HOLD = "hold"
    BLOCK = "block"


class SafetyCheckRequest(WireModel):
    """Body of ``runSafetyCheck`` (C-005)."""

    thread_id: str = Field(min_length=1, max_length=64)
    sender_type: SenderType
    direction: SafetyDirection
    body: str = Field(min_length=1, max_length=_MESSAGE_BODY_MAX_LENGTH)
    participant_age_status: ParticipantAgeStatus


class SafetyCheckResponse(BaseModel):
    """One classification and the delivery decision it produces (C-005)."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    decision: SafetyDecision
    risk_category: RiskCategory
    severity: float = Field(ge=0, le=1)
    rationale: str = Field(max_length=_RATIONALE_MAX_LENGTH)
    checked_at: datetime


class ProblemCode(StrEnum):
    """The typed failure classes C-005 declares."""

    MALFORMED_REQUEST = "malformed_request"
    NOT_FOUND = "not_found"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    RATE_LIMITED = "rate_limited"


class DomainProblem(BaseModel):
    """RFC 9457 problem details with C-005's failure code."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str | None = None
    correlation_id: str
    code: ProblemCode


__all__ = [
    "CreateReportRequest",
    "DomainProblem",
    "ParticipantAgeStatus",
    "ProblemCode",
    "ReportPage",
    "ReportRead",
    "RiskCategory",
    "SafetyCheckRequest",
    "SafetyCheckResponse",
    "SafetyDecision",
    "SafetyDirection",
]
