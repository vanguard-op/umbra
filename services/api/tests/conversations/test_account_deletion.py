"""Account deletion closes threads, lapses approvals, and frees the address.

FEAT-015 and NFR-031 make the deletion request one transaction: the removal window
is recorded, every open thread the owner participates in closes once with a close
time, every pending approval lapses without executing, and once the window passes
the address starts a fresh account with no history from the deleted one. Reports
stay pseudonymous safety cases (C-001 revision 20, Screens 3 and 24).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from conversation_helpers import (
    NOW,
    add_message,
    create_block,
    create_friendship,
    create_pending_approval,
    create_thread,
    create_user,
    get_shadow,
)
from sqlalchemy import select

from app.errors import ProblemException
from app.gateway.principal import SessionStore
from app.identity.deletion import SqlAccountRecords
from app.identity.passkeys import VerifiedCredential
from app.identity.repository import IdentityStores, SqlPasskeyStore, SqlUserStore
from app.identity.service import IdentityService
from app.identity.tokens import EmailCodeStore, RefreshTokenStore
from app.persistence.models.connections import Connection
from app.persistence.models.conversations import Message, Thread, ThreadParticipant
from app.persistence.models.enums import (
    ApprovalStatus,
    ConnectionProvider,
    ConnectionStatus,
    MemoryKind,
    MemoryStatus,
    ReportCategory,
    ReportSource,
    ReportStatus,
    SenderType,
    ThreadKind,
    ThreadStatus,
    UserStatus,
)
from app.persistence.models.identity import Shadow, User
from app.persistence.models.memory import ShadowMemory
from app.persistence.models.safety import Report
from app.persistence.models.social import Block, Friendship
from app.policy.service import PolicyService
from app.shadows.repository import SqlShadowStore
from app.shadows.service import ShadowService


class _NoopAnalytics:
    def emit(self, *args: object, **kwargs: object) -> None:
        return None


class _RegistrationPasskeys:
    async def verify_registration(
        self, *, email: str, challenge_id: str, credential: dict
    ) -> VerifiedCredential:
        return VerifiedCredential(
            credential_id="credential-1",
            public_key=b"cose-key",
            sign_count=0,
            transports=("internal",),
        )

    async def register_credential(
        self, *, user_id: str, verified: VerifiedCredential
    ) -> None:
        return None


class _Attestations:
    async def consume(self, token: str) -> bool:
        return True

    async def issue(self) -> tuple[str, datetime]:
        return "attestation-token", NOW + timedelta(minutes=5)


def _service(session, redis, *, now: datetime = NOW) -> IdentityService:
    return IdentityService(
        stores=IdentityStores(
            users=SqlUserStore(session),
            passkeys=SqlPasskeyStore(session),
        ),
        shadows=ShadowService(
            shadows=SqlShadowStore(session),
            model_version="test-model",
            commit=session.commit,
        ),
        policy=PolicyService.for_session(session),
        passkeys=_RegistrationPasskeys(),
        attestations=_Attestations(),
        email_codes=EmailCodeStore(redis, ttl_seconds=600, max_attempts=5),
        refresh_tokens=RefreshTokenStore(redis, 30),
        sessions=SessionStore(redis, 1800),
        analytics=_NoopAnalytics(),
        email_sender=None,
        photos=None,
        commit=session.commit,
        access_token_ttl_seconds=1800,
        email_code_ttl_seconds=600,
        account_records=SqlAccountRecords(session),
        clock=lambda: now,
    )


async def _thread_row(database, thread_id: str) -> Thread:
    async with database.session() as session:
        row = await session.get(Thread, thread_id)
        assert row is not None
        return row


async def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


async def test_account_deletion_records_the_window_and_closes_every_open_thread(
    database, fake_redis
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    await create_friendship(database, requester_id=dana.id, addressee_id=jonas.id)
    owner_thread = await create_thread(
        database, kind=ThreadKind.OWNER_SHADOW, participant_ids=[dana.id]
    )
    pair_thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    already_closed = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        status=ThreadStatus.CLOSED,
    )
    earlier = NOW - timedelta(days=2)
    async with database.session() as session:
        closed_row = await session.get(Thread, already_closed.id)
        assert closed_row is not None
        closed_row.closed_at = earlier
        await session.commit()
    _action, approval = await create_pending_approval(
        database,
        thread=pair_thread,
        owner=dana,
        shadow=await get_shadow(database, dana.id),
    )

    async with database.session() as session:
        await _service(session, fake_redis).delete_me(user_id=dana.id)

    async with database.session() as session:
        owner = await session.get(User, dana.id)
        assert owner is not None
        assert owner.status is UserStatus.DELETED
        assert await _as_utc(owner.deletion_scheduled_for) == NOW + timedelta(days=30)
        refreshed_approval = await session.get(type(approval), approval.id)
        assert refreshed_approval is not None
        assert refreshed_approval.status is ApprovalStatus.EXPIRED

    for thread_id in (owner_thread.id, pair_thread.id):
        row = await _thread_row(database, thread_id)
        assert row.status is ThreadStatus.CLOSED
        assert await _as_utc(row.closed_at) == NOW
    unchanged = await _thread_row(database, already_closed.id)
    assert await _as_utc(unchanged.closed_at) == earlier


async def test_registration_inside_the_window_is_refused(database, fake_redis) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    async with database.session() as session:
        row = await session.get(User, dana.id)
        assert row is not None
        row.status = UserStatus.DELETED
        row.deletion_scheduled_for = NOW + timedelta(hours=1)
        await session.commit()

    async with database.session() as session:
        with pytest.raises(ProblemException) as refused:
            await _service(session, fake_redis).register(
                email=dana.email,
                attestation_token="attestation-token",
                challenge_id="challenge",
                credential={"id": "credential-1"},
            )

    assert refused.value.status == 409
    async with database.session() as session:
        users = list((await session.scalars(select(User))).all())
    assert [row.id for row in users] == [dana.id]


async def test_registration_after_the_window_starts_a_fresh_account(
    database, fake_redis
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    await create_friendship(database, requester_id=dana.id, addressee_id=jonas.id)
    await create_block(database, user_id=dana.id, blocked_user_id=jonas.id)
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        status=ThreadStatus.CLOSED,
        last_message_at=NOW,
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        sender_user_id=dana.id,
        body="See you Thursday.",
    )
    shadow = await get_shadow(database, dana.id)
    report_id = str(uuid4())
    async with database.session() as session:
        old = await session.get(User, dana.id)
        assert old is not None
        old.status = UserStatus.DELETED
        old.deletion_scheduled_for = NOW - timedelta(minutes=1)
        session.add(
            ShadowMemory(
                id=str(uuid4()),
                shadow_id=shadow.id,
                kind=MemoryKind.FACT,
                content="Dana prefers the Blue Door.",
                confidence=0.9,
                status=MemoryStatus.ACTIVE,
                created_at=NOW,
                updated_at=NOW,
            )
        )
        session.add(
            Connection(
                id=str(uuid4()),
                user_id=dana.id,
                provider=ConnectionProvider.GOOGLE,
                scopes="calendar.readonly",
                status=ConnectionStatus.ACTIVE,
                token_ref="vault/ref",
                connected_at=NOW,
            )
        )
        session.add(
            Report(
                id=report_id,
                reporter_user_id=dana.id,
                reporter_ref="reporter-ref",
                source=ReportSource.USER,
                thread_id=thread.id,
                category=ReportCategory.HARASSMENT,
                detail="Unwanted contact.",
                status=ReportStatus.OPEN,
                created_at=NOW,
            )
        )
        await session.commit()

    async with database.session() as session:
        session_result = await _service(session, fake_redis).register(
            email=dana.email,
            attestation_token="attestation-token",
            challenge_id="challenge",
            credential={"id": "credential-1"},
        )

    fresh_id = session_result.user.id
    assert fresh_id != dana.id
    async with database.session() as session:
        assert await session.get(User, dana.id) is None
        fresh = await session.get(User, fresh_id)
        assert fresh is not None
        assert fresh.status is UserStatus.ACTIVE
        assert fresh.deletion_scheduled_for is None

        assert await session.scalar(
            select(Shadow).where(Shadow.user_id == dana.id)
        ) is None
        fresh_shadow = await session.scalar(
            select(Shadow).where(Shadow.user_id == fresh_id)
        )
        assert fresh_shadow is not None
        assert await session.scalar(
            select(ShadowMemory).where(
                ShadowMemory.shadow_id == shadow.id
            )
        ) is None
        assert await session.scalar(
            select(Friendship).where(
                (Friendship.requester_id == dana.id)
                | (Friendship.addressee_id == dana.id)
            )
        ) is None
        assert await session.scalar(
            select(Block).where(Block.user_id == dana.id)
        ) is None
        assert await session.scalar(
            select(Connection).where(
                Connection.user_id == dana.id
            )
        ) is None
        assert await session.scalar(
            select(ThreadParticipant).where(
                ThreadParticipant.user_id == dana.id
            )
        ) is None
        message = await session.scalar(
            select(Message).where(Message.thread_id == thread.id)
        )
        assert message is None

        report = await session.get(Report, report_id)
        assert report is not None
        assert report.reporter_user_id is None
        assert report.reporter_ref == "reporter-ref"
        assert report.category is ReportCategory.HARASSMENT
