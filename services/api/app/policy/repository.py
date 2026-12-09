"""Async SQLAlchemy access to the ``policy_rules`` table (C-001, FEAT-005).

This is the only module that reads or writes policy rows. Queries are owner-scoped
in SQL, so fetching a row and checking ownership in Python is never necessary.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models.enums import ActionCategory, PolicyScopeType
from app.persistence.models.policy import PolicyRule


@dataclass(frozen=True)
class RuleCursor:
    """The keyset position of the last row on a page."""

    created_at: datetime
    rule_id: str


def encode_cursor(rule: PolicyRule) -> str:
    """Encode a row position as the contract's opaque ``nextCursor``."""
    payload = json.dumps(
        {"createdAt": rule.created_at.isoformat(), "id": rule.id},
        separators=(",", ":"),
    )
    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")


def decode_cursor(value: str) -> RuleCursor:
    """Decode a cursor, raising ``ValueError`` for a malformed or forged value."""
    try:
        raw = base64.urlsafe_b64decode(value.encode("ascii")).decode("utf-8")
        payload = json.loads(raw)
        created_at = datetime.fromisoformat(payload["createdAt"])
        rule_id = payload["id"]
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("The cursor is not readable.") from exc
    if not isinstance(rule_id, str) or not rule_id:
        raise ValueError("The cursor is not readable.")
    return RuleCursor(created_at=created_at, rule_id=rule_id)


class PolicyStore(Protocol):
    """The persistence operations the policy service needs.

    Tests substitute an in-memory store, so the service never depends on a live
    database to exercise its rules.
    """

    async def list_rules(
        self,
        user_id: str,
        *,
        scope_type: PolicyScopeType | None = None,
        action_category: ActionCategory | None = None,
        after: RuleCursor | None = None,
        limit: int = 50,
    ) -> Sequence[PolicyRule]: ...

    async def get_rule(self, user_id: str, rule_id: str) -> PolicyRule | None: ...

    async def find_conflict(
        self,
        user_id: str,
        *,
        scope_type: PolicyScopeType,
        scope_id: str | None,
        action_category: ActionCategory,
        exclude_rule_id: str | None = None,
    ) -> PolicyRule | None: ...

    async def rules_for_decision(
        self,
        user_id: str,
        action_category: ActionCategory,
    ) -> Sequence[PolicyRule]: ...

    async def add(self, rule: PolicyRule) -> None: ...

    async def delete(self, rule: PolicyRule) -> None: ...

    async def delete_group_rules(
        self, user_id: str, group_id: str
    ) -> Sequence[PolicyRule]: ...

    async def commit(self) -> None: ...


class PolicyRepository:
    """The SQLAlchemy implementation of :class:`PolicyStore`."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_rules(
        self,
        user_id: str,
        *,
        scope_type: PolicyScopeType | None = None,
        action_category: ActionCategory | None = None,
        after: RuleCursor | None = None,
        limit: int = 50,
    ) -> Sequence[PolicyRule]:
        statement = select(PolicyRule).where(PolicyRule.user_id == user_id)
        if scope_type is not None:
            statement = statement.where(PolicyRule.scope_type == scope_type)
        if action_category is not None:
            statement = statement.where(PolicyRule.action_category == action_category)
        if after is not None:
            statement = statement.where(
                or_(
                    PolicyRule.created_at > after.created_at,
                    and_(
                        PolicyRule.created_at == after.created_at,
                        PolicyRule.id > after.rule_id,
                    ),
                )
            )
        statement = statement.order_by(PolicyRule.created_at, PolicyRule.id).limit(limit)
        result = await self._session.execute(statement)
        return result.scalars().all()

    async def get_rule(self, user_id: str, rule_id: str) -> PolicyRule | None:
        statement = select(PolicyRule).where(
            PolicyRule.id == rule_id,
            PolicyRule.user_id == user_id,
        )
        result = await self._session.execute(statement)
        return result.scalar_one_or_none()

    async def find_conflict(
        self,
        user_id: str,
        *,
        scope_type: PolicyScopeType,
        scope_id: str | None,
        action_category: ActionCategory,
        exclude_rule_id: str | None = None,
    ) -> PolicyRule | None:
        statement = select(PolicyRule).where(
            PolicyRule.user_id == user_id,
            PolicyRule.scope_type == scope_type,
            PolicyRule.action_category == action_category,
        )
        if scope_id is None:
            statement = statement.where(PolicyRule.scope_id.is_(None))
        else:
            statement = statement.where(PolicyRule.scope_id == scope_id)
        if exclude_rule_id is not None:
            statement = statement.where(PolicyRule.id != exclude_rule_id)
        result = await self._session.execute(statement.limit(1))
        return result.scalar_one_or_none()

    async def rules_for_decision(
        self,
        user_id: str,
        action_category: ActionCategory,
    ) -> Sequence[PolicyRule]:
        statement = select(PolicyRule).where(
            PolicyRule.user_id == user_id,
            PolicyRule.action_category == action_category,
        )
        result = await self._session.execute(statement)
        return result.scalars().all()

    async def add(self, rule: PolicyRule) -> None:
        self._session.add(rule)

    async def delete(self, rule: PolicyRule) -> None:
        await self._session.delete(rule)

    async def delete_group_rules(
        self, user_id: str, group_id: str
    ) -> Sequence[PolicyRule]:
        """Delete every rule the owner scoped to one friend group.

        FEAT-005 makes a group's deletion remove its group-scoped rules, so this
        runs inside the caller's unit of work and never commits; the friend graph
        owns the transaction and emits EVT-027 only after it commits.
        """
        statement = select(PolicyRule).where(
            PolicyRule.user_id == user_id,
            PolicyRule.scope_type == PolicyScopeType.GROUP,
            PolicyRule.scope_id == group_id,
        )
        rules = (await self._session.scalars(statement)).all()
        for rule in rules:
            await self._session.delete(rule)
        return rules

    async def commit(self) -> None:
        await self._session.commit()
