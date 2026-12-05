"""First-run policy defaults (FEAT-005, C-001).

A new owner sees messaging and scheduling allowed, purchases requiring approval,
and data sharing blocked, with a 24-hour approval window wherever a decision is
``ask``. The policy service seeds these rows when identity creates an account; the
resolver also falls back to the same table when a user has no rule for a category,
so a deleted default keeps the documented behaviour.
"""

from __future__ import annotations

from datetime import datetime
from typing import NamedTuple

from app.persistence.models._common import new_identifier, utcnow
from app.persistence.models.enums import ActionCategory, PolicyDecision, PolicyScopeType
from app.persistence.models.policy import PolicyRule

DEFAULT_APPROVAL_WINDOW_MINUTES = 1440

# FEAT-005 acceptance criteria: the default decision per action category.
DEFAULT_DECISIONS: dict[ActionCategory, PolicyDecision] = {
    ActionCategory.MESSAGING: PolicyDecision.ALLOW,
    ActionCategory.SCHEDULING: PolicyDecision.ALLOW,
    ActionCategory.PURCHASES: PolicyDecision.ASK,
    ActionCategory.DATA_SHARING: PolicyDecision.BLOCK,
}


class DefaultRuleSpec(NamedTuple):
    """The declarative shape of one first-run rule."""

    action_category: ActionCategory
    decision: PolicyDecision


def default_rule_specs() -> tuple[DefaultRuleSpec, ...]:
    """Return the default rule shape in a stable category order."""
    return tuple(
        DefaultRuleSpec(action_category=category, decision=decision)
        for category, decision in DEFAULT_DECISIONS.items()
    )


def build_default_rules(
    user_id: str,
    *,
    now: datetime | None = None,
) -> list[PolicyRule]:
    """Build the four first-run rules for one owner.

    The caller adds and commits them in its own unit of work. Timestamps are
    supplied explicitly so a seed is reproducible in tests.
    """
    timestamp = now or utcnow()
    return [
        PolicyRule(
            id=new_identifier(),
            user_id=user_id,
            scope_type=PolicyScopeType.GLOBAL,
            scope_id=None,
            action_category=spec.action_category,
            decision=spec.decision,
            spend_limit_cents=None,
            quiet_start=None,
            quiet_end=None,
            approval_window_minutes=DEFAULT_APPROVAL_WINDOW_MINUTES,
            created_at=timestamp,
            updated_at=timestamp,
        )
        for spec in default_rule_specs()
    ]
