"""PolicyRule table (``docs/Umbra/schema.md``; FEAT-005, C-001).

A rule maps one action category and scope to allow, ask, or block. The approval
window it carries sets ``Approval.expiresAt`` when an ask decision produces an
approval (C-001 revision 1).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import ActionCategory, PolicyDecision, PolicyScopeType


class PolicyRule(Base):
    """One owner rule that maps an action category and scope to a decision."""

    __tablename__ = "policy_rules"
    __table_args__ = (
        # A global or category rule scopes to an action category and carries no
        # scope id; a relationship or group rule names the Friendship or
        # FriendGroup it scopes (FEAT-005).
        CheckConstraint(
            "(scope_type IN ('global', 'category') AND scope_id IS NULL) "
            "OR (scope_type IN ('relationship', 'group') AND scope_id IS NOT NULL)",
            name="scope_id_matches_scope_type",
        ),
        CheckConstraint(
            "spend_limit_cents IS NULL OR spend_limit_cents >= 0",
            name="spend_limit_non_negative",
        ),
        CheckConstraint(
            "approval_window_minutes IS NULL OR approval_window_minutes >= 1",
            name="approval_window_positive",
        ),
        Index("ix_policy_rules_scope", "user_id", "scope_type", "scope_id", "action_category"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    scope_type: Mapped[PolicyScopeType] = mapped_column(
        enum_type(PolicyScopeType, "policy_scope_type"), nullable=False
    )
    scope_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    action_category: Mapped[ActionCategory] = mapped_column(
        enum_type(ActionCategory, "action_category"), nullable=False
    )
    decision: Mapped[PolicyDecision] = mapped_column(
        enum_type(PolicyDecision, "policy_decision"), nullable=False
    )
    spend_limit_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quiet_start: Mapped[str | None] = mapped_column(String(8), nullable=True)
    quiet_end: Mapped[str | None] = mapped_column(String(8), nullable=True)
    approval_window_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
