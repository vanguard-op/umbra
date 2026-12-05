"""Request and response models for the policy routes (C-001, C-005, FEAT-005).

Field aliases are the camel-case names in ``.contracts/schemas/PolicyRule.json``
and the C-005 boundary; Python uses snake_case internally. Unknown fields are
rejected at the boundary so a client cannot smuggle an undeclared property into
the service layer.
"""

from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    model_serializer,
    model_validator,
)
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    PolicyDecision,
    PolicyScopeType,
    RiskLevel,
    TargetService,
)

_TIME_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")
_SCOPED_TYPES = frozenset({PolicyScopeType.RELATIONSHIP, PolicyScopeType.GROUP})


def validate_quiet_window(start: str, end: str) -> None:
    """Reject a malformed quiet-hours window (FEAT-005, Screen 13).

    Equal bounds are valid and mean no window. A start later than the end is a
    valid overnight window that wraps midnight. Only a boundary that is not a
    local clock time is rejected.
    """
    if not _TIME_PATTERN.match(start) or not _TIME_PATTERN.match(end):
        raise ValueError("quiet hours must use HH:MM or HH:MM:SS")


def validate_scope(scope_type: PolicyScopeType, scope_id: str | None) -> None:
    """A scoped rule names its Friendship or FriendGroup; a broad rule does not."""
    if scope_type in _SCOPED_TYPES and not scope_id:
        raise ValueError(f"scopeId is required for a {scope_type.value} rule")
    if scope_type not in _SCOPED_TYPES and scope_id is not None:
        raise ValueError(f"scopeId is not allowed for a {scope_type.value} rule")


class PolicyRuleRead(BaseModel):
    """A PolicyRule as C-001 returns it."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )

    id: str
    user_id: str
    scope_type: PolicyScopeType
    scope_id: str | None = None
    action_category: ActionCategory
    decision: PolicyDecision
    spend_limit_cents: int | None = None
    quiet_start: str | None = None
    quiet_end: str | None = None
    approval_window_minutes: int | None = None
    created_at: datetime
    updated_at: datetime

    @model_serializer(mode="wrap")
    def _omit_none(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        """Omit unset optional properties (C-001 revision 9, PolicyRule).

        ``spendLimitCents`` is absent for a rule with no ceiling, and a cleared
        limit is absent on the next read rather than sent as null. The response
        page keeps its own required nullable cursor, so this lives on the item
        model instead of a route-level ``exclude_none``.
        """
        return {key: value for key, value in handler(self).items() if value is not None}


class PolicyRulePage(BaseModel):
    """A cursor page of PolicyRule entities."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    items: list[PolicyRuleRead]
    next_cursor: str | None = Field(alias="nextCursor")


class CreatePolicyRuleRequest(BaseModel):
    """Body of ``createPolicyRule``."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    scope_type: PolicyScopeType
    scope_id: str | None = Field(default=None, min_length=1, max_length=36)
    action_category: ActionCategory
    decision: PolicyDecision
    spend_limit_cents: int | None = Field(default=None, ge=0)
    quiet_start: str | None = Field(default=None, max_length=8)
    quiet_end: str | None = Field(default=None, max_length=8)
    approval_window_minutes: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _check_scope_and_quiet_hours(self) -> Self:
        validate_scope(self.scope_type, self.scope_id)
        if (self.quiet_start is None) != (self.quiet_end is None):
            raise ValueError("quietStart and quietEnd must be supplied together")
        if self.quiet_start is not None and self.quiet_end is not None:
            validate_quiet_window(self.quiet_start, self.quiet_end)
        return self


class UpdatePolicyRuleRequest(BaseModel):
    """Body of ``updatePolicyRule``; omitted properties keep their value."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    scope_type: PolicyScopeType | None = None
    scope_id: str | None = Field(default=None, min_length=1, max_length=36)
    action_category: ActionCategory | None = None
    decision: PolicyDecision | None = None
    spend_limit_cents: int | None = Field(default=None, ge=0)
    quiet_start: str | None = Field(default=None, max_length=8)
    quiet_end: str | None = Field(default=None, max_length=8)
    approval_window_minutes: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _check_patch(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("at least one property must be supplied")
        for required in ("scope_type", "action_category", "decision"):
            if required in self.model_fields_set and getattr(self, required) is None:
                raise ValueError(f"{to_camel(required)} cannot be null")
        if self.quiet_start is not None and self.quiet_end is not None:
            validate_quiet_window(self.quiet_start, self.quiet_end)
        return self


class ProposedAction(BaseModel):
    """The Action-shaped proposal C-005 evaluates; it is never executed.

    ``category`` uses the ``Action`` entity's vocabulary (``purchase``,
    ``data_share``), which the service maps to the ``PolicyRule`` categories.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    category: ActionClass
    target_service: TargetService
    description: str = Field(max_length=500)
    risk_level: RiskLevel
    cost_cents: int = Field(ge=0)


class PolicyDecisionScope(BaseModel):
    """The relationship and group scope a decision is evaluated within (C-005).

    The runtime passes the friendship identifier and the friend-group identifiers
    the thread context returned. An absent scope means only category- and
    global-scoped rules can match; the engine never infers one.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    friendship_id: str | None = Field(default=None, min_length=1)
    group_ids: list[str] = Field(default_factory=list)


class PolicyDecisionRequest(BaseModel):
    """Body of ``requestPolicyDecision`` (C-005)."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    owner_user_id: str = Field(min_length=1)
    actor_shadow_id: str = Field(min_length=1)
    thread_id: str = Field(min_length=1)
    scope: PolicyDecisionScope | None = None
    proposed_action: ProposedAction


class PolicyDecisionResponse(BaseModel):
    """One deterministic decision with the rule that produced it (C-005).

    Optional properties are omitted rather than sent as ``null`` so the payload
    matches the schema's declared string and integer types.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    decision_id: str
    decision: PolicyDecision
    matched_rule_id: str | None = None
    approval_window_minutes: int | None = Field(default=None, ge=1)
    reason: str = Field(max_length=300)
    evaluated_at: datetime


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
