"""Account purge: the window, every store, idempotence, and retry (FEAT-015, NFR-031).

A deleted account is removed at or after its recorded deadline and not before
it. Reports stay pseudonymous, audit stays under its own retention, and the
account row goes last so the address is usable only after removal completes.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta

import pytest
from conftest import (
    DELETION_ACTIONS,
    DELETION_APPROVALS,
    DELETION_AUDIT,
    DELETION_BLOCKS,
    DELETION_CONNECTIONS,
    DELETION_DIGEST_ITEMS,
    DELETION_DIGESTS,
    DELETION_FRIENDSHIPS,
    DELETION_GROUP_MEMBERS,
    DELETION_GROUPS,
    DELETION_HOLDS,
    DELETION_INVITES,
    DELETION_MEMORIES,
    DELETION_MESSAGES,
    DELETION_PARTICIPANTS,
    DELETION_PASSKEYS,
    DELETION_POLICY,
    DELETION_PREFERENCES,
    DELETION_REPORTS,
    DELETION_SHADOWS,
    DELETION_THREADS,
    DELETION_USERS,
    DELETION_VOICES,
    DeletionSeeder,
    FakePhotoStore,
    FakeScheduler,
    MutableClock,
    make_envelope,
)
from sqlalchemy import func, insert, select

from workers.idempotency import EffectKeyGuard
from workers.jobs.deletion import (
    DELETION_PURGE_TOPIC,
    DELETION_SCHEDULE_TOPIC,
    DeletionJobs,
    DeletionJobSettings,
    RedisRefreshSessions,
)
from workers.retry import RetryableJobError

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)


def _tick() -> object:
    return make_envelope(
        DELETION_SCHEDULE_TOPIC,
        {"tickAt": NOW.isoformat()},
        job_id="deletion-tick",
    )


def _purge(user_id: str) -> object:
    return make_envelope(
        DELETION_PURGE_TOPIC,
        {"userId": user_id},
        job_id=f"deletion-purge:{user_id}",
    )


async def _count(database, table, *conditions) -> int:
    async with database.session_scope() as session:
        statement = select(func.count()).select_from(table)
        for condition in conditions:
            statement = statement.where(condition)
        return int(await session.scalar(statement) or 0)


async def _row(database, table, *conditions):
    async with database.session_scope() as session:
        statement = select(table)
        for condition in conditions:
            statement = statement.where(condition)
        return (await session.execute(statement)).mappings().first()


async def test_sweep_queues_accounts_at_or_before_the_deadline(
    deletion_jobs: DeletionJobs,
    deletion_seeder: DeletionSeeder,
    scheduler: FakeScheduler,
) -> None:
    before = await deletion_seeder.account(
        email="before@example.test", scheduled_for=NOW - timedelta(hours=1)
    )
    at = await deletion_seeder.account(email="at@example.test", scheduled_for=NOW)
    after = await deletion_seeder.account(
        email="after@example.test", scheduled_for=NOW + timedelta(seconds=1)
    )

    await deletion_jobs.handle_schedule(_tick())

    queued = {
        envelope.payload["userId"]
        for topic, envelope, _delay in scheduler.scheduled
        if topic == DELETION_PURGE_TOPIC
    }
    assert queued == {before.user_id, at.user_id}
    assert after.user_id not in queued
    assert any(topic == DELETION_SCHEDULE_TOPIC for topic, _envelope, _delay in scheduler.scheduled)


async def test_sweep_is_bounded_per_run(
    deletion_database,
    fake_redis,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
    photo_store: FakePhotoStore,
    deletion_seeder: DeletionSeeder,
) -> None:
    for index in range(3):
        await deletion_seeder.account(
            email=f"bounded-{index}@example.test",
            scheduled_for=NOW - timedelta(minutes=index + 1),
        )
    jobs = DeletionJobs(
        settings=DeletionJobSettings(account_batch_size=2),
        database=deletion_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        photos=photo_store,
        sessions=RedisRefreshSessions(fake_redis),
        clock=notification_clock,
    )

    await jobs.handle_schedule(_tick())

    queued = [
        envelope for topic, envelope, _delay in scheduler.scheduled if topic == DELETION_PURGE_TOPIC
    ]
    assert len(queued) == 2


async def test_purge_removes_every_store_and_frees_the_email(
    deletion_jobs: DeletionJobs,
    deletion_database,
    deletion_seeder: DeletionSeeder,
    photo_store: FakePhotoStore,
    fake_redis,
) -> None:
    seeded = await deletion_seeder.account(email="owner@example.test", scheduled_for=NOW)
    digest = "digest-token"
    session_id = "session-1"
    await fake_redis.set(f"auth:refresh-user:{seeded.user_id}", json.dumps([digest]))
    await fake_redis.set(
        f"auth:refresh:{digest}",
        json.dumps(
            {"userId": seeded.user_id, "sessionId": session_id, "expiresAt": NOW.isoformat()}
        ),
    )
    await fake_redis.set(f"auth:refresh-session:{session_id}", digest)

    await deletion_jobs.handle_purge(_purge(seeded.user_id))

    # The account row goes last, so the address becomes reusable exactly when
    # removal has completed (NFR-031).
    assert (
        await _count(deletion_database, DELETION_USERS, DELETION_USERS.c.id == seeded.user_id) == 0
    )
    assert (
        await _count(
            deletion_database, DELETION_USERS, DELETION_USERS.c.id == seeded.counterpart_id
        )
        == 1
    )
    async with deletion_database.session_scope() as session:
        await session.execute(
            insert(DELETION_USERS).values(
                id="replacement",
                display_name="New Owner",
                email="owner@example.test",
                photo_url=None,
                locale="en-US",
                time_zone="Etc/UTC",
                role="user",
                age_attested_at=NOW,
                status="active",
                deletion_scheduled_for=None,
                created_at=NOW,
            )
        )

    # Profile, shadow, memories, passkeys.
    assert await _count(deletion_database, DELETION_PASSKEYS) == 0
    assert await _count(deletion_database, DELETION_SHADOWS) == 0
    assert await _count(deletion_database, DELETION_MEMORIES) == 0

    # Messages, holds, actions, and approvals.
    assert await _count(deletion_database, DELETION_MESSAGES) == 1
    remaining_message = await _row(deletion_database, DELETION_MESSAGES)
    assert remaining_message["id"] == seeded.counterpart_message_id
    assert await _count(deletion_database, DELETION_HOLDS) == 0
    assert await _count(deletion_database, DELETION_ACTIONS) == 0
    assert await _count(deletion_database, DELETION_APPROVALS) == 0

    # Connections, invites (owned and addressed to the address), blocks,
    # friendships, voices, groups, memberships, policy, preferences, digests.
    assert await _count(deletion_database, DELETION_CONNECTIONS) == 0
    assert await _count(deletion_database, DELETION_INVITES) == 0
    assert await _count(deletion_database, DELETION_BLOCKS) == 0
    assert await _count(deletion_database, DELETION_FRIENDSHIPS) == 0
    assert await _count(deletion_database, DELETION_VOICES) == 0
    assert (
        await _count(
            deletion_database, DELETION_GROUPS, DELETION_GROUPS.c.owner_id == seeded.user_id
        )
        == 0
    )
    assert (
        await _count(
            deletion_database,
            DELETION_GROUP_MEMBERS,
            DELETION_GROUP_MEMBERS.c.user_id == seeded.user_id,
        )
        == 0
    )
    assert await _count(deletion_database, DELETION_POLICY) == 0
    assert await _count(deletion_database, DELETION_PREFERENCES) == 0
    assert await _count(deletion_database, DELETION_DIGESTS) == 0
    assert await _count(deletion_database, DELETION_DIGEST_ITEMS) == 0

    # Threads remain for the counterpart; only the deleted account's
    # participation and messages are gone.
    assert (
        await _count(deletion_database, DELETION_THREADS, DELETION_THREADS.c.id == seeded.thread_id)
        == 1
    )
    assert (
        await _count(
            deletion_database,
            DELETION_PARTICIPANTS,
            DELETION_PARTICIPANTS.c.user_id == seeded.user_id,
        )
        == 0
    )

    # Reports stay pseudonymous: link cleared, reference kept.
    report = await _row(
        deletion_database, DELETION_REPORTS, DELETION_REPORTS.c.id == seeded.report_id
    )
    assert report is not None
    assert report["reporter_user_id"] is None
    assert report["reporter_ref"] is not None
    counterpart_report = await _row(
        deletion_database, DELETION_REPORTS, DELETION_REPORTS.c.id == seeded.counterpart_report_id
    )
    assert counterpart_report["reporter_user_id"] == seeded.counterpart_id

    # Audit keeps its own retention and is never touched by the purge.
    assert (
        await _count(deletion_database, DELETION_AUDIT, DELETION_AUDIT.c.id == seeded.audit_id) == 1
    )

    # The photo object and refresh sessions are cleared before the row.
    assert photo_store.deleted == [seeded.photo_key]
    assert await fake_redis.get(f"auth:refresh-user:{seeded.user_id}") is None
    assert await fake_redis.get(f"auth:refresh:{digest}") is None
    assert await fake_redis.get(f"auth:refresh-session:{session_id}") is None


async def test_purge_before_the_deadline_leaves_the_account(
    deletion_jobs: DeletionJobs,
    deletion_database,
    deletion_seeder: DeletionSeeder,
    photo_store: FakePhotoStore,
) -> None:
    seeded = await deletion_seeder.account(
        email="early@example.test", scheduled_for=NOW + timedelta(seconds=1)
    )

    await deletion_jobs.handle_purge(_purge(seeded.user_id))

    assert (
        await _count(deletion_database, DELETION_USERS, DELETION_USERS.c.id == seeded.user_id) == 1
    )
    assert photo_store.deleted == []
    assert await _count(deletion_database, DELETION_MESSAGES) == 3


async def test_rerun_is_idempotent(
    deletion_jobs: DeletionJobs,
    deletion_database,
    deletion_seeder: DeletionSeeder,
    photo_store: FakePhotoStore,
) -> None:
    seeded = await deletion_seeder.account(email="again@example.test", scheduled_for=NOW)

    await deletion_jobs.handle_purge(_purge(seeded.user_id))
    await deletion_jobs.handle_purge(_purge(seeded.user_id))

    assert (
        await _count(deletion_database, DELETION_USERS, DELETION_USERS.c.id == seeded.user_id) == 0
    )
    assert photo_store.calls == 1


async def test_partial_failure_retries_and_completes(
    deletion_jobs: DeletionJobs,
    deletion_database,
    deletion_seeder: DeletionSeeder,
    photo_store: FakePhotoStore,
) -> None:
    seeded = await deletion_seeder.account(email="retry@example.test", scheduled_for=NOW)
    photo_store.fail_times = 1

    with pytest.raises(RetryableJobError):
        await deletion_jobs.handle_purge(_purge(seeded.user_id))

    # The object-store failure aborts before the transaction, so the account is
    # unchanged and a retry can finish the same work.
    assert (
        await _count(deletion_database, DELETION_USERS, DELETION_USERS.c.id == seeded.user_id) == 1
    )
    assert (
        await _count(
            deletion_database,
            DELETION_REPORTS,
            DELETION_REPORTS.c.reporter_user_id == seeded.user_id,
        )
        == 1
    )

    await deletion_jobs.handle_purge(_purge(seeded.user_id))

    assert (
        await _count(deletion_database, DELETION_USERS, DELETION_USERS.c.id == seeded.user_id) == 0
    )
    assert photo_store.deleted == [seeded.photo_key]


async def test_purge_logs_counts_without_personal_data(
    deletion_jobs: DeletionJobs,
    deletion_seeder: DeletionSeeder,
    caplog,
) -> None:
    seeded = await deletion_seeder.account(
        email="private@example.test", display_name="Private Person"
    )

    with caplog.at_level(logging.INFO, logger="workers.deletion"):
        await deletion_jobs.handle_purge(_purge(seeded.user_id))

    records = [record for record in caplog.records if record.name == "workers.deletion"]
    assert any(getattr(record, "accountsPurged", None) == 1 for record in records)
    serialized = " ".join(
        f"{key}={value}" for record in records for key, value in record.__dict__.items()
    )
    assert "private@example.test" not in serialized
    assert "Private Person" not in serialized
