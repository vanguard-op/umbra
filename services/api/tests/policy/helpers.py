"""Shared policy test doubles and builders."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError

from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
)
from app.persistence.models.policy import PolicyRule
from app.policy.repository import RuleCursor

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


def make_rule(
    *,
    rule_id: str,
    user_id: str = "user-1",
    scope_type: PolicyScopeType = PolicyScopeType.GLOBAL,
    scope_id: str | None = None,
    action_category: ActionCategory = ActionCategory.MESSAGING,
    decision: PolicyDecision = PolicyDecision.ALLOW,
    spend_limit_cents: int | None = None,
    quiet_start: str | None = None,
    quiet_end: str | None = None,
    approval_window_minutes: int | None = None,
    created_at: datetime = NOW,
    updated_at: datetime = NOW,
) -> PolicyRule:
    """Build a detached PolicyRule for the pure resolver and the fake store."""
    return PolicyRule(
        id=rule_id,
        user_id=user_id,
        scope_type=scope_type,
        scope_id=scope_id,
        action_category=action_category,
        decision=decision,
        spend_limit_cents=spend_limit_cents,
        quiet_start=quiet_start,
        quiet_end=quiet_end,
        approval_window_minutes=approval_window_minutes,
        created_at=created_at,
        updated_at=updated_at,
    )


class InMemoryPolicyStore:
    """A PolicyStore double that keeps rows in a list and can simulate an outage."""

    def __init__(self) -> None:
        self.rules: list[PolicyRule] = []
        self.commits = 0
        self.fail_reads = False

    async def list_rules(
        self,
        user_id: str,
        *,
        scope_type: PolicyScopeType | None = None,
        action_category: ActionCategory | None = None,
        after: RuleCursor | None = None,
        limit: int = 50,
    ) -> Sequence[PolicyRule]:
        rows = [rule for rule in self.rules if rule.user_id == user_id]
        if scope_type is not None:
            rows = [rule for rule in rows if rule.scope_type is scope_type]
        if action_category is not None:
            rows = [rule for rule in rows if rule.action_category is action_category]
        rows.sort(key=lambda rule: (rule.created_at, rule.id))
        if after is not None:
            rows = [
                rule
                for rule in rows
                if (rule.created_at, rule.id) > (after.created_at, after.rule_id)
            ]
        return rows[:limit]

    async def get_rule(self, user_id: str, rule_id: str) -> PolicyRule | None:
        return next(
            (
                rule
                for rule in self.rules
                if rule.id == rule_id and rule.user_id == user_id
            ),
            None,
        )

    async def find_conflict(
        self,
        user_id: str,
        *,
        scope_type: PolicyScopeType,
        scope_id: str | None,
        action_category: ActionCategory,
        exclude_rule_id: str | None = None,
    ) -> PolicyRule | None:
        return next(
            (
                rule
                for rule in self.rules
                if rule.user_id == user_id
                and rule.scope_type is scope_type
                and rule.scope_id == scope_id
                and rule.action_category is action_category
                and rule.id != exclude_rule_id
            ),
            None,
        )

    async def rules_for_decision(
        self,
        user_id: str,
        action_category: ActionCategory,
    ) -> Sequence[PolicyRule]:
        if self.fail_reads:
            raise SQLAlchemyError("store unavailable")
        return [
            rule
            for rule in self.rules
            if rule.user_id == user_id and rule.action_category is action_category
        ]

    async def add(self, rule: PolicyRule) -> None:
        self.rules.append(rule)

    async def delete(self, rule: PolicyRule) -> None:
        self.rules.remove(rule)

    async def delete_group_rules(
        self, user_id: str, group_id: str
    ) -> Sequence[PolicyRule]:
        matched = [
            rule
            for rule in self.rules
            if rule.user_id == user_id
            and rule.scope_type is PolicyScopeType.GROUP
            and rule.scope_id == group_id
        ]
        for rule in matched:
            self.rules.remove(rule)
        return matched

    async def commit(self) -> None:
        self.commits += 1
