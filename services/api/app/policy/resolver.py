"""The pure policy resolver (FEAT-005, C-001, NFR-023).

``resolve_policy`` is deterministic and side-effect free: the same rule set,
scope, action, spend, and injected ``now`` always produce the same decision. It
performs no I/O and reads no ambient clock, so the action path can re-evaluate an
open approval after a rule change and reach the same answer the store would.

Scope precedence is the most specific applicable rule: relationship, then group,
then category, then global. When two rules share a scope level (two groups that
both contain the recipient), the stricter decision wins, then the most recently
updated rule, then the identifier, so the result never depends on row order.

The returned reason names the class of match, never rule text, so a blocked
recipient can be told the boundary without exposing the owner's rule.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
)
from app.persistence.models.policy import PolicyRule
from app.policy.defaults import DEFAULT_APPROVAL_WINDOW_MINUTES, DEFAULT_DECISIONS

# Most specific first. A relationship rule beats a group rule, a group beats a
# category, and a category beats the account-wide global level.
_SCOPE_PRECEDENCE: dict[PolicyScopeType, int] = {
    PolicyScopeType.RELATIONSHIP: 4,
    PolicyScopeType.GROUP: 3,
    PolicyScopeType.CATEGORY: 2,
    PolicyScopeType.GLOBAL: 1,
}

_DECISION_STRICTNESS: dict[PolicyDecision, int] = {
    PolicyDecision.ALLOW: 1,
    PolicyDecision.ASK: 2,
    PolicyDecision.BLOCK: 3,
}


class PolicyReason(StrEnum):
    """Why a decision was reached, safe to show outside the owner's account."""

    DEFAULT = "default"
    GLOBAL_RULE = "global_rule"
    CATEGORY_RULE = "category_rule"
    GROUP_RULE = "group_rule"
    RELATIONSHIP_RULE = "relationship_rule"
    SPEND_LIMIT = "spend_limit"
    DEGRADED = "degraded"


_REASON_FOR_SCOPE: dict[PolicyScopeType, PolicyReason] = {
    PolicyScopeType.GLOBAL: PolicyReason.GLOBAL_RULE,
    PolicyScopeType.CATEGORY: PolicyReason.CATEGORY_RULE,
    PolicyScopeType.GROUP: PolicyReason.GROUP_RULE,
    PolicyScopeType.RELATIONSHIP: PolicyReason.RELATIONSHIP_RULE,
}


@dataclass(frozen=True)
class ResolutionScope:
    """The relationship and groups an action is being taken within.

    ``relationship_id`` is the Friendship identifier for a one-to-one action.
    ``group_ids`` holds every FriendGroup the action's participants share with the
    owner. Both are empty for account-wide work.
    """

    relationship_id: str | None = None
    group_ids: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class PolicyResolution:
    """One deterministic decision with its matched rule and effective window.

    ``matched_rule`` is for the owner-facing path; a recipient-facing block must
    read only ``reason`` and never serialize the rule.
    """

    decision: PolicyDecision
    reason: PolicyReason
    matched_rule: PolicyRule | None = None
    matched_rule_id: str | None = None
    matched_scope_type: PolicyScopeType | None = None
    approval_window_minutes: int | None = None
    quiet_hours_active: bool = False
    degraded: bool = False


def _applies(rule: PolicyRule, scope: ResolutionScope) -> bool:
    if rule.scope_type in (PolicyScopeType.GLOBAL, PolicyScopeType.CATEGORY):
        return True
    if rule.scope_type == PolicyScopeType.RELATIONSHIP:
        return scope.relationship_id is not None and rule.scope_id == scope.relationship_id
    if rule.scope_type == PolicyScopeType.GROUP:
        return rule.scope_id is not None and rule.scope_id in scope.group_ids
    return False


def _rank(rule: PolicyRule) -> tuple[int, int, datetime, str]:
    # Larger tuples win. ``updated_at`` may be naive on SQLite and aware on
    # PostgreSQL, so normalise it before comparing two rows from the same store.
    updated = (rule.updated_at or datetime.min).replace(tzinfo=None)
    return (
        _SCOPE_PRECEDENCE[rule.scope_type],
        _DECISION_STRICTNESS[rule.decision],
        updated,
        rule.id,
    )


def _matched_rule(rules: Sequence[PolicyRule], scope: ResolutionScope) -> PolicyRule | None:
    applicable = [rule for rule in rules if _applies(rule, scope)]
    if not applicable:
        return None
    return max(applicable, key=_rank)


def _clock_minutes(value: str) -> int:
    """Parse an ``HH:MM`` or ``HH:MM:SS`` local time into minutes since midnight."""
    parts = value.split(":")
    hour, minute = int(parts[0]), int(parts[1])
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        raise ValueError("quiet hours must be a valid local time")
    return hour * 60 + minute


def quiet_hours_active(rule: PolicyRule, now: datetime) -> bool:
    """Return whether ``now`` falls in the matched rule's quiet window.

    ``now`` is the owner's local time: the caller supplies it, because the rule
    carries no timezone. The start is inclusive and the end is exclusive. Equal
    bounds mean no window; a start later than the end is an overnight window that
    wraps midnight.
    """
    if not rule.quiet_start or not rule.quiet_end:
        return False
    start = _clock_minutes(rule.quiet_start)
    end = _clock_minutes(rule.quiet_end)
    current = now.hour * 60 + now.minute
    if start == end:
        return False
    if start < end:
        return start <= current < end
    return current >= start or current < end


def _approval_window(rule: PolicyRule | None) -> int:
    if rule is not None and rule.approval_window_minutes is not None:
        return rule.approval_window_minutes
    return DEFAULT_APPROVAL_WINDOW_MINUTES


def resolve_policy(
    rules: Sequence[PolicyRule],
    *,
    action_category: ActionCategory,
    now: datetime,
    scope: ResolutionScope | None = None,
    spend_cents: int | None = None,
) -> PolicyResolution:
    """Resolve one action against the owner's rules.

    Spend limits only constrain purchases. A limit of zero therefore blocks
    spending (by requiring approval for any amount) while leaving messaging
    untouched, as FEAT-005 requires. An allowed purchase without a recorded spend
    cannot be proven under the limit, so it requires approval.
    """
    context = scope or ResolutionScope()
    category_rules = [rule for rule in rules if rule.action_category == action_category]
    rule = _matched_rule(category_rules, context)

    if rule is None:
        decision = DEFAULT_DECISIONS[action_category]
        return PolicyResolution(
            decision=decision,
            reason=PolicyReason.DEFAULT,
            approval_window_minutes=(
                _approval_window(None) if decision == PolicyDecision.ASK else None
            ),
        )

    decision = rule.decision
    reason = _REASON_FOR_SCOPE[rule.scope_type]
    quiet = quiet_hours_active(rule, now)

    if action_category == ActionCategory.PURCHASES and decision == PolicyDecision.ALLOW:
        limit = rule.spend_limit_cents
        if limit is not None and (spend_cents is None or spend_cents > limit):
            decision = PolicyDecision.ASK
            reason = PolicyReason.SPEND_LIMIT

    return PolicyResolution(
        decision=decision,
        reason=reason,
        matched_rule=rule,
        matched_rule_id=rule.id,
        matched_scope_type=rule.scope_type,
        approval_window_minutes=(
            _approval_window(rule) if decision == PolicyDecision.ASK else None
        ),
        quiet_hours_active=quiet,
    )


def degraded_resolution() -> PolicyResolution:
    """Return the documented fallback when the rule store cannot answer.

    FEAT-005 is explicit: an unavailable policy service falls back to ``ask`` and
    surfaces the degraded state. It never defaults to allow.
    """
    return PolicyResolution(
        decision=PolicyDecision.ASK,
        reason=PolicyReason.DEGRADED,
        approval_window_minutes=DEFAULT_APPROVAL_WINDOW_MINUTES,
        degraded=True,
    )
