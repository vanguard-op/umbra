"""The identity SQL stores against a real migrated schema.

The query shape — an owner-scoped lookup and a case-insensitive address match — is
what the route fakes cannot prove, so it runs on an in-memory database built from the
same ORM metadata the migrations produce.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.identity.repository import SqlUserStore, new_user
from app.persistence import Base
from app.persistence.models import Shadow, User
from app.persistence.models._common import new_identifier, utcnow
from app.persistence.models.enums import (
    ShadowStatus,
    ShadowTone,
    UserLocale,
    UserRole,
)
from app.shadows.repository import SqlShadowStore

_TABLES = [User.__table__, Shadow.__table__]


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
