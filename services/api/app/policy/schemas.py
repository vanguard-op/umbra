"""Request and response models for the policy routes (C-001, FEAT-005).

Field aliases are the camel-case names in ``.contracts/schemas/PolicyRule.json``;
Python uses snake_case internally. Unknown fields are rejected at the boundary so
a client cannot smuggle an undeclared property into the service layer.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
)

_TIME_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")
_SCOPED_TYPES = frozenset({PolicyScopeType.RELATIONSHIP, PolicyScopeType.GROUP})


def validate_quiet_window(start: str, end: str) -> None:
    """Reject a malformed or non-advancing quiet-hours window (Screen 13)."""
    if not _TIME_PATTERN.match(start) or not _TIME_PATTERN.match(end):
        raise ValueError("quiet hours must use HH:MM or HH:MM:SS")
    if end <= start:
        raise ValueError("quiet hours must end after they start")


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
