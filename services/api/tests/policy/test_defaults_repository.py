"""First-run policy seeding against a real migrated schema (FEAT-005).

The default rows are written by the policy module on account creation; the route
doubles cannot prove the SQL shape, so this runs on an in-memory database built
from the same ORM metadata the migrations produce.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.persistence import Base
from app.persistence.models import PolicyRule, User
from app.persistence.models._common import utcnow
from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.policy.service import PolicyService

_TABLES = [User.__table__, PolicyRule.__table__]


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(
            lambda sync_connection: Base.metadata.create_all(
                sync_connection, tables=_TABLES
            )
        )
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as database_session:
        yield database_session
    await engine.dispose()


async def _add_user(session: AsyncSession, email: str = "dana@example.com") -> User:
    user = User(
        display_name="Dana Whitfield",
        email=email,
        locale=UserLocale.EN_US,
        role=UserRole.USER,
        age_attested_at=utcnow(),
        status=UserStatus.ACTIVE,
    )
    session.add(user)
    await session.commit()
    return user


async def test_seed_defaults_writes_the_feat_005_rules(session: AsyncSession):
    user = await _add_user(session)

    await PolicyService.for_session(session).seed_defaults(user.id)

    rules = (
        await session.scalars(select(PolicyRule).where(PolicyRule.user_id == user.id))
    ).all()
    assert len(rules) == 4
    by_category = {rule.action_category: rule for rule in rules}
    assert by_category[ActionCategory.MESSAGING].decision is PolicyDecision.ALLOW
    assert by_category[ActionCategory.SCHEDULING].decision is PolicyDecision.ALLOW
    assert by_category[ActionCategory.PURCHASES].decision is PolicyDecision.ASK
    assert by_category[ActionCategory.PURCHASES].approval_window_minutes == 1440
    assert by_category[ActionCategory.DATA_SHARING].decision is PolicyDecision.BLOCK
    assert all(rule.scope_type.value == "global" for rule in rules)
