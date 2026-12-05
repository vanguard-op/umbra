"""The under-18 suspension operation (FEAT-011, NFR-021).

The identity operation suspends a detected minor, writes the suspension and the
escalation through the audit module, and stays idempotent when the same signal is
seen again. An audit failure rolls the account change back so the caller can fail
closed instead of reporting a suspension that did not happen.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import SQLAlchemyError

from app.audit.models import AuditEvent
from app.errors import ProblemException
from app.identity.service import (
    MINOR_ESCALATION_ACTION,
    AccountSuspensionService,
    SuspensionOutcome,
)
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models._common import new_identifier
from app.persistence.models.enums import (
    ActorRole,
    AuditTargetType,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import User

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "identity-suspension.sqlite3"
    database = Database(f"sqlite+aiosqlite:///{path}")

    @event.listens_for(database.engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection: object, _record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        yield database
    finally:
        await database.dispose()


class FailingAudit:
    """An audit writer that reports the store as unavailable."""

    def __init__(self, session: object) -> None:
        self._session = session

    async def record_suspension(self, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store unavailable")

    async def record_escalation(self, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store unavailable")


async def add_user(database: Database, *, status: UserStatus = UserStatus.ACTIVE) -> str:
    user_id = new_identifier()
    async with database.session() as session:
        session.add(
            User(
                id=user_id,
                display_name="Dana Whitfield",
                email=f"{user_id}@example.test",
                locale=UserLocale.EN_US,
                role=UserRole.USER,
                age_attested_at=NOW,
                status=status,
                created_at=NOW,
            )
        )
        await session.commit()
    return user_id


async def read_user(database: Database, user_id: str) -> User | None:
    async with database.session() as session:
        return await session.get(User, user_id)


async def read_events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        rows = await session.scalars(select(AuditEvent).order_by(AuditEvent.created_at))
        return list(rows.all())


async def test_a_detected_minor_is_suspended_and_escalated_once(database: Database) -> None:
    user_id = await add_user(database)
    service = AccountSuspensionService(database=database)

    outcome = await service.suspend_for_detected_minor(
        user_id=user_id, thread_id="thread-1"
    )

    assert outcome is SuspensionOutcome.SUSPENDED
    user = await read_user(database, user_id)
    assert user is not None
    assert user.status is UserStatus.SUSPENDED

    events = await read_events(database)
    assert len(events) == 2
    suspension = next(item for item in events if item.action == "suspend_user")
    assert suspension.actor_id == "system"
    assert suspension.actor_role is ActorRole.SYSTEM
    assert suspension.target_type is AuditTargetType.USER
    assert suspension.target_id == user_id
    assert suspension.reason

    escalation = next(item for item in events if item.action == MINOR_ESCALATION_ACTION)
    assert escalation.actor_id == "system"
    assert escalation.actor_role is ActorRole.SYSTEM
    assert escalation.target_type is AuditTargetType.THREAD
    assert escalation.target_id == "thread-1"
    assert escalation.reason


async def test_repeat_detection_writes_nothing_more(database: Database) -> None:
    user_id = await add_user(database)
    service = AccountSuspensionService(database=database)

    first = await service.suspend_for_detected_minor(user_id=user_id, thread_id="thread-1")
    second = await service.suspend_for_detected_minor(user_id=user_id, thread_id="thread-1")

    assert first is SuspensionOutcome.SUSPENDED
    assert second is SuspensionOutcome.ALREADY_SUSPENDED
    assert len(await read_events(database)) == 2
    user = await read_user(database, user_id)
    assert user is not None
    assert user.status is UserStatus.SUSPENDED


async def test_an_audit_failure_leaves_the_account_active(database: Database) -> None:
    user_id = await add_user(database)
    service = AccountSuspensionService(database=database, audit_factory=FailingAudit)

    with pytest.raises(SQLAlchemyError):
        await service.suspend_for_detected_minor(user_id=user_id, thread_id="thread-1")

    user = await read_user(database, user_id)
    assert user is not None
    assert user.status is UserStatus.ACTIVE
    assert await read_events(database) == []


@pytest.mark.parametrize("role", [ActorRole.USER, ActorRole.SUPPORT])
async def test_a_role_without_enforcement_cannot_suspend(
    database: Database, role: ActorRole
) -> None:
    user_id = await add_user(database)
    service = AccountSuspensionService(database=database)

    with pytest.raises(ProblemException) as raised:
        await service.suspend_for_detected_minor(user_id=user_id, actor_role=role)

    assert raised.value.status == 403
    user = await read_user(database, user_id)
    assert user is not None
    assert user.status is UserStatus.ACTIVE
    assert await read_events(database) == []


@pytest.mark.parametrize(
    "role", [ActorRole.SYSTEM, ActorRole.TRUST_SAFETY, ActorRole.TRUST_SAFETY_LEAD]
)
async def test_every_enforcement_role_can_suspend(
    database: Database, role: ActorRole
) -> None:
    user_id = await add_user(database)
    service = AccountSuspensionService(database=database)

    outcome = await service.suspend_for_detected_minor(user_id=user_id, actor_role=role)

    assert outcome is SuspensionOutcome.SUSPENDED


async def test_a_missing_account_is_not_found(database: Database) -> None:
    service = AccountSuspensionService(database=database)

    outcome = await service.suspend_for_detected_minor(user_id="missing-user")

    assert outcome is SuspensionOutcome.NOT_FOUND
    assert await read_events(database) == []


async def test_a_deleted_account_is_not_resuspended(database: Database) -> None:
    user_id = await add_user(database, status=UserStatus.DELETED)
    service = AccountSuspensionService(database=database)

    outcome = await service.suspend_for_detected_minor(user_id=user_id)

    assert outcome is SuspensionOutcome.DELETED
    assert await read_events(database) == []
