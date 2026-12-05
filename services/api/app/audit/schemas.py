"""Validated audit payloads (NFR-021, FEAT-011 AC5, ``AuditEvent``).

The write schema rejects an entry without an actor, the actor's role at the time
of the action, an action name, a target, or a non-empty reason before it reaches
the session. The read schema mirrors the entity and emits the contract's
camelCase property names.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.persistence.models.enums import ActorRole, AuditTargetType

Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=36)]
ActionName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
ReasonText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class AuditEntry(BaseModel):
    """One privileged-action entry to append to the audit log."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    actor_id: Identifier
    actor_role: ActorRole
    action: ActionName
    target_type: AuditTargetType
    target_id: Identifier
    reason: ReasonText


class AuditQuery(BaseModel):
    """Filters and cursor for the newest-first audit read path."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    cursor: str | None = Field(default=None, max_length=512)
    limit: int = Field(default=50, ge=1, le=100)
    actor_role: ActorRole | None = Field(default=None, alias="actorRole")
    action: str | None = Field(default=None, min_length=1, max_length=120)
    target_type: AuditTargetType | None = Field(default=None, alias="targetType")
    created_from: datetime | None = Field(default=None, alias="from")
    created_to: datetime | None = Field(default=None, alias="to")

    @field_validator("action")
    @classmethod
    def _strip_action(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("action must not be empty")
        return stripped

    @field_validator("created_from", "created_to")
    @classmethod
    def _normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class AuditEventRead(BaseModel):
    """The ``AuditEvent`` entity shape the admin surface reads."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    actorId: str = Field(validation_alias="actor_id")
    actorRole: ActorRole = Field(validation_alias="actor_role")
    action: str
    targetType: AuditTargetType = Field(validation_alias="target_type")
    targetId: str = Field(validation_alias="target_id")
    reason: str
    createdAt: datetime = Field(validation_alias="created_at")


class AuditEventPage(BaseModel):
    """One cursor page of audit entries, newest first."""

    model_config = ConfigDict(extra="forbid")

    items: list[AuditEventRead]
    nextCursor: str | None


__all__ = [
    "AuditEntry",
    "AuditEventPage",
    "AuditEventRead",
    "AuditQuery",
]
