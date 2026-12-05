"""The identity SQL stores against a real migrated schema.

The query shape — an owner-scoped lookup and a case-insensitive address match — is
what the route fakes cannot prove, so it runs on an in-memory database built from the
same ORM metadata the migrations produce.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.identity.passkeys import StoredCredential
from app.identity.repository import SqlPasskeyStore, SqlUserStore, new_user
from app.persistence import Base
from app.persistence.models import PasskeyCredential, Shadow, User
from app.persistence.models._common import new_identifier, utcnow
from app.persistence.models.enums import (
    ShadowStatus,
    ShadowTone,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.shadows.repository import SqlShadowStore

_TABLES = [User.__table__, PasskeyCredential.__table__, Shadow.__table__]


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


async def test_passkey_round_trip_updates_counter_and_last_used(session: AsyncSession):
    user = await _add_user(session)
    store = SqlPasskeyStore(session)
    created_at = utcnow()
    await store.save(
        StoredCredential(
            credential_id="credential-1",
            user_id=user.id,
            public_key=b"\x01\x02\x03",
            sign_count=0,
            transports=("internal", "hybrid"),
            created_at=created_at,
            last_used_at=created_at,
        )
    )
    await session.commit()

    stored = await store.get("credential-1")
    assert stored is not None
    assert stored.user_id == user.id
    assert stored.public_key == b"\x01\x02\x03"
    assert stored.transports == ("internal", "hybrid")
    # SQLite returns a naive timestamp; the value is still the same UTC instant.
    assert stored.last_used_at.replace(tzinfo=UTC) == created_at

    used_at = created_at + timedelta(seconds=60)
    await store.record_assertion("credential-1", sign_count=9, used_at=used_at)
    await session.commit()

    advanced = await store.get("credential-1")
    assert advanced is not None
    assert advanced.sign_count == 9
    assert advanced.last_used_at.replace(tzinfo=UTC) == used_at


async def test_deleting_an_account_removes_only_its_passkeys(session: AsyncSession):
    owner = await _add_user(session, email="owner@example.com")
    other = await _add_user(session, email="other@example.com")
    store = SqlPasskeyStore(session)
    for credential_id, user_id in (("owner-key", owner.id), ("other-key", other.id)):
        await store.save(
            StoredCredential(
                credential_id=credential_id,
                user_id=user_id,
                public_key=b"\x01",
                sign_count=0,
                transports=(),
            )
        )
    await session.commit()

    await store.delete_for_user(owner.id)
    await session.commit()

    assert await store.get("owner-key") is None
    assert await store.get("other-key") is not None


async def test_listing_passkeys_returns_the_owner_projection(session: AsyncSession):
    """C-001 revision 4: the device list carries no credential secret."""
    owner = await _add_user(session, email="owner@example.com")
    other = await _add_user(session, email="other@example.com")
    store = SqlPasskeyStore(session)
    created_at = utcnow()
    for credential_id, user_id in (("owner-key", owner.id), ("other-key", other.id)):
        await store.save(
            StoredCredential(
                credential_id=credential_id,
                user_id=user_id,
                public_key=b"\x01\x02",
                sign_count=0,
                transports=("internal", "hybrid"),
                created_at=created_at,
                last_used_at=created_at,
            )
        )
    await session.commit()

    rows = await store.list_for_user(owner.id, cursor=None, limit=50)

    assert [row.id for row in rows] != []
    assert rows[0].id != "owner-key"
    assert rows[0].transports == "internal hybrid"
    assert rows[0].created_at.replace(tzinfo=UTC) == created_at
    assert rows[0].last_used_at.replace(tzinfo=UTC) == created_at
    assert not hasattr(rows[0], "credential_id")
    assert not hasattr(rows[0], "public_key")


async def test_deleting_an_owned_passkey_removes_only_that_row(session: AsyncSession):
    owner = await _add_user(session, email="owner@example.com")
    other = await _add_user(session, email="other@example.com")
    store = SqlPasskeyStore(session)
    for credential_id, user_id in (
        ("owner-key-1", owner.id),
        ("owner-key-2", owner.id),
        ("other-key", other.id),
    ):
        await store.save(
            StoredCredential(
                credential_id=credential_id,
                user_id=user_id,
                public_key=b"\x01",
                sign_count=0,
                transports=(),
            )
        )
    await session.commit()
    owned = await store.list_for_user(owner.id, cursor=None, limit=50)
    target = owned[0]

    removed = await store.delete_owned(owner.id, target.id)
    await session.commit()

    assert removed is True
    assert await store.delete_owned(other.id, target.id) is False
    remaining = await store.list_for_user(owner.id, cursor=None, limit=50)
    assert len(remaining) == 1
    assert len(await store.list_for_user(other.id, cursor=None, limit=50)) == 1


async def test_pending_account_has_no_attestation_time(session: AsyncSession) -> None:
    user = new_user(
        email="pending@example.com",
        display_name="Pending Owner",
        locale=UserLocale.EN_US,
    )
    assert user.status is UserStatus.PENDING
    assert user.age_attested_at is None

    await SqlUserStore(session).add(user)
    await session.commit()

    loaded = await SqlUserStore(session).get_by_id(user.id)
    assert loaded is not None
    assert loaded.age_attested_at is None
