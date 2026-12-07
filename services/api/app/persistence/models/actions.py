"""Action and Approval tables (FEAT-006, FEAT-007, C-001).

An Action carries an internal idempotency key with a unique constraint, so a
duplicate execution fails in the database as well as the application check. An
Approval stores ``expires_at``; a request past that instant cannot be decided and
reports as expired (C-001 revision 1).

Revision 11 adds the category ``parameters`` payload and the immutable
``versions`` snapshots the owner decided; the action's current description,
parameters, and cost are the values in force, and an approved edit appends one
approved version while preserving the proposed one (FEAT-007 AC3, FEAT-008).

Revision 12 adds ``failure_reason``: the one plain-language reason a failed
action shows on Action Detail. Only a failed action carries it, and the executor
writes it from the outcome it observed, never from a provider response body,
token, or card datum (FEAT-006, FEAT-008, Screen 16, C-001 revision 12).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    event,
)
from sqlalchemy.orm import Mapped, Mapper, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    ApprovalStatus,
    RiskLevel,
    TargetService,
)


class Action(Base):
    """One proposed or executed action a shadow takes on the owner's behalf."""

    __tablename__ = "actions"
    __table_args__ = (
        CheckConstraint("cost_cents >= 0", name="cost_non_negative"),
        Index("ix_actions_thread_id", "thread_id"),
        Index("ix_actions_owner_user_id", "owner_user_id"),
        Index("ix_actions_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    thread_id: Mapped[str] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"), nullable=False
    )
    actor_shadow_id: Mapped[str] = mapped_column(
        ForeignKey("shadows.id", ondelete="CASCADE"), nullable=False
    )
    owner_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[ActionClass] = mapped_column(
        enum_type(ActionClass, "action_class"), nullable=False
    )
    target_service: Mapped[TargetService] = mapped_column(
        enum_type(TargetService, "target_service"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    # The category-specific payload the executor uses. A purchase carries the
    # merchant, amount, and currency; the other categories carry their own
    # fields (schema.md, C-001 revision 11).
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        enum_type(RiskLevel, "risk_level"), nullable=False
    )
    status: Mapped[ActionStatus] = mapped_column(
        enum_type(ActionStatus, "action_status"), nullable=False
    )
    reversible: Mapped[bool] = mapped_column(Boolean, nullable=False)
    cost_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    external_reference: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Present only while status is failed; the executor writes a plain-language
    # reason owned by the product and clears it on every other transition
    # (schema.md, C-001 revision 12). Rows that predate revision 12 stay null.
    failure_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # Immutable snapshots: the proposed version always, then the approved version
    # when the owner edited a parameter before approving (schema.md). Each entry
    # is an ActionVersion; a new list is assigned on edit so the change is tracked.
    versions: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    # Internal execution guard, derived from thread, owner, and plan hash
    # (architecture: Action Executor). It is not an entity property in schema.md.
    idempotency_key: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, default=new_identifier
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


@event.listens_for(Action, "before_insert")
def _fill_missing_action_plan(
    _mapper: Mapper[Any], _connection: Any, target: Action
) -> None:
    """Give an action inserted outside the proposal path a proposed version.

    The proposal service always writes both fields. This guard keeps the
    invariant C-001 revision 11 states — every Action carries at least its
    proposed version — true for a fixture, an import, or a future write path that
    constructs the row directly.
    """
    if target.parameters is None:
        target.parameters = {}
    if not target.versions:
        created_at = target.created_at or utcnow()
        target.created_at = created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        target.versions = [
            {
                "versionNumber": 1,
                "source": "proposed",
                "description": target.description,
                "parameters": target.parameters,
                "costCents": target.cost_cents,
                "createdAt": created_at.astimezone(UTC)
                .isoformat()
                .replace("+00:00", "Z"),
            }
        ]


class Approval(Base):
    """One owner decision required before an action may run."""

    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint(
            "(status IN ('pending', 'expired') AND decided_at IS NULL) "
            "OR (status IN ('approved', 'denied') AND decided_at IS NOT NULL)",
            name="decision_matches_status",
        ),
        Index("ix_approvals_owner_status", "owner_user_id", "status"),
        Index("ix_approvals_expires_at", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    action_id: Mapped[str] = mapped_column(
        ForeignKey("actions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    owner_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[ApprovalStatus] = mapped_column(
        enum_type(ApprovalStatus, "approval_status"), nullable=False
    )
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
