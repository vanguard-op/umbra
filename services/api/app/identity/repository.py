"""Async persistence for accounts and the default policy.

The repository is the only place identity SQL lives. Every lookup by identifier is
an owner-scoped query: the caller's ``user_id`` is a predicate, never a Python
check after a row is fetched (services/api/AGENTS.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.models import PolicyRule, User
from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
    UserLocale,
    UserRole,
    UserStatus,
)


class UserStore(Protocol):
    """Account persistence the identity service depends on."""

    async def get_by_id(self, user_id: str) -> User | None: ...

    async def get_by_email(self, email: str) -> User | None: ...

    async def add(self, user: User) -> None: ...


class PolicyStore(Protocol):
    """Default policy persistence a new account receives."""

    async def seed_defaults(self, user_id: str) -> None: ...


class SqlUserStore:
    """``User`` reads and writes bound to one request session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: str) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        result = await self._session.scalars(
            select(User).where(User.email == normalized).limit(1)
        )
        return result.one_or_none()

    async def add(self, user: User) -> None:
        self._session.add(user)
        await self._session.flush()


# FEAT-005: a new account starts with messaging and scheduling allowed, purchases
# requiring approval, data sharing blocked, and a 24-hour window for every ask.
DEFAULT_POLICY_RULES: tuple[dict[str, object], ...] = (
    {
        "scope_type": PolicyScopeType.GLOBAL,
        "action_category": ActionCategory.MESSAGING,
        "decision": PolicyDecision.ALLOW,
    },
    {
        "scope_type": PolicyScopeType.GLOBAL,
        "action_category": ActionCategory.SCHEDULING,
        "decision": PolicyDecision.ALLOW,
    },
    {
        "scope_type": PolicyScopeType.GLOBAL,
        "action_category": ActionCategory.PURCHASES,
        "decision": PolicyDecision.ASK,
        "approval_window_minutes": 1440,
    },
    {
        "scope_type": PolicyScopeType.GLOBAL,
        "action_category": ActionCategory.DATA_SHARING,
        "decision": PolicyDecision.BLOCK,
    },
)

DEFAULT_APPROVAL_WINDOW_MINUTES = 1440


class SqlPolicyStore:
    """Seeds the FEAT-005 default rules for one account."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def seed_defaults(self, user_id: str) -> None:
        self._session.add_all(
            [
                PolicyRule(
                    user_id=user_id,
                    scope_id=None,
                    spend_limit_cents=None,
                    quiet_start=None,
                    quiet_end=None,
                    **rule,
                )
                for rule in DEFAULT_POLICY_RULES
            ]
        )
        await self._session.flush()


@dataclass
class IdentityStores:
    """The stores one request's identity service composes."""

    users: UserStore
    policy: PolicyStore


def new_user(
    *,
    email: str,
    display_name: str,
    locale: UserLocale,
    age_attested_at: datetime,
    status: UserStatus = UserStatus.ACTIVE,
    role: UserRole = UserRole.USER,
) -> User:
    """Build a ``User`` row with the server-owned defaults C-001 declares."""
    return User(
        email=email.strip().lower(),
        display_name=display_name,
        locale=locale,
        role=role,
        age_attested_at=age_attested_at,
        status=status,
        photo_url=None,
    )
