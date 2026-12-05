"""The identity SQL stores against a real migrated schema.

The query shape — an owner-scoped lookup, a case-insensitive address match, and the
default policy rows — is what the route fakes cannot prove, so it runs on an
in-memory database built from the same ORM metadata the migrations produce.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.identity.models import PolicyRule
from app.identity.repository import SqlPolicyStore, SqlUserStore, new_user
from app.persistence import Base
from app.persistence.models import Shadow, User
from app.persistence.models._common import new_identifier, utcnow
from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    ShadowStatus,
    ShadowTone,
    UserLocale,
    UserRole,
)
from app.shadows.repository import SqlShadowStore

_TABLES = [User.__table__, Shadow.__table__, PolicyRule.__table__]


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


async def _add_user(session: AsyncSession, email: str = "Dana@Example.com") -> User:
    store = SqlUserStore(session)
    user = new_user(
        email=email,
        display_name="Dana Whitfield",
        locale=UserLocale.EN_US,
        age_attested_at=utcnow(),
        role=UserRole.USER,
    )
    await store.add(user)
    await session.commit()
    return user


async def test_user_round_trip_and_address_lookup(session: AsyncSession):
    store = SqlUserStore(session)
    created = await _add_user(session)

    assert (await store.get_by_id(created.id)) is not None
    found = await store.get_by_email("dana@example.COM")
    assert found is not None
    assert found.id == created.id
    assert found.email == "dana@example.com"
    assert await store.get_by_email("other@example.com") is None


async def test_shadow_lookup_is_scoped_to_its_owner(session: AsyncSession):
    user = await _add_user(session)
    store = SqlShadowStore(session)
    shadow = Shadow(
        id=new_identifier(),
        user_id=user.id,
        name="Echo",
        tone=ShadowTone.WARM,
        status=ShadowStatus.ACTIVE,
        model_version="test-model",
        created_at=utcnow(),
    )
    await store.add(shadow)
    await session.commit()

    found = await store.get_for_user(user.id)

    assert found is not None
    assert found.id == shadow.id
    assert await store.get_for_user(new_identifier()) is None


async def test_default_policy_is_seeded_with_the_feat_005_rules(session: AsyncSession):
    user = await _add_user(session)

    await SqlPolicyStore(session).seed_defaults(user.id)
    await session.commit()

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
