"""Digest build, ordering, quiet-hour hold, failure, and retention (FEAT-012).

Screen 27 reads the digest the builder writes, and NFR-042 bounds its history.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from conftest import (
    DIGEST_ITEMS,
    DIGESTS,
    DigestSeeder,
    FakeScheduler,
    MutableClock,
    make_envelope,
)
from sqlalchemy import literal_column, select

from workers.jobs.digests import (
    DIGEST_BUILD_TOPIC,
    DIGEST_REBUILD_TOPIC,
    DIGEST_RELEASE_TOPIC,
    DIGEST_SCHEDULE_TOPIC,
    DigestItemCategory,
    DigestJobs,
    DigestState,
    enqueue_digest_tick,
)
from workers.jobs.notifications import NOTIFICATION_DELIVERY_TOPIC, NotificationKind
from workers.retry import RetryableJobError

PERIOD_START = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
PERIOD_END = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


def _at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC)


def _instant(value: datetime) -> datetime:
    """Return a UTC instant even when the SQLite driver drops the offset."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _build_payload(user_id: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "userId": user_id,
        "periodStart": PERIOD_START.isoformat(),
        "periodEnd": PERIOD_END.isoformat(),
    }
    payload.update(overrides)
    return payload


async def _rows(database, statement):
    async with database.session_scope() as session:
        return (await session.execute(statement)).mappings().all()


async def _digests(database) -> list[dict[str, object]]:
    return [
        dict(row) for row in await _rows(database, select(DIGESTS).order_by(DIGESTS.c.period_end))
    ]


async def _items(database) -> list[dict[str, object]]:
    return [
        dict(row)
        for row in await _rows(
            database,
            select(DIGEST_ITEMS).order_by(literal_column("rowid")),
        )
    ]


async def test_build_records_every_category_in_display_order(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    owner = await digest_seeder.owner()
    closed_thread = await digest_seeder.thread(owner, status="closed", last_message_at=_at(4, 10))
    executed_action = await digest_seeder.action(
        owner,
        closed_thread,
        status="executed",
        created_at=_at(4, 11),
        executed_at=_at(4, 11),
    )
    awaiting_action = await digest_seeder.action(
        owner,
        closed_thread,
        status="proposed",
        created_at=_at(4, 8),
        executed_at=None,
    )
    await digest_seeder.approval(owner, awaiting_action, status="pending", created_at=_at(4, 8))
    failed_action = await digest_seeder.action(
        owner,
        closed_thread,
        status="failed",
        created_at=_at(4, 12),
        executed_at=_at(4, 12),
    )
    paused_thread = await digest_seeder.thread(
        owner,
        status="paused",
        last_message_at=_at(4, 13),
        paused_at=_at(4, 13),
        pause_causes=["owner"],
    )
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    digests = await _digests(digest_database)
    assert len(digests) == 1
    digest = digests[0]
    assert digest["user_id"] == owner
    assert digest["state"] == DigestState.DELIVERED.value
    assert digest["delivered_at"] is not None

    items = await _items(digest_database)
    assert [item["category"] for item in items] == [
        DigestItemCategory.PENDING_APPROVAL.value,
        DigestItemCategory.RESOLVED_THREAD.value,
        DigestItemCategory.EXECUTED_ACTION.value,
        DigestItemCategory.UNFINISHED.value,
        DigestItemCategory.UNFINISHED.value,
    ]
    assert [item["target_id"] for item in items] == [
        awaiting_action,
        closed_thread,
        executed_action,
        paused_thread,
        failed_action,
    ]
    assert {item["category"] for item in items} == {
        "pending_approval",
        "resolved_thread",
        "executed_action",
        "unfinished",
    }


async def test_a_thread_that_went_quiet_before_it_closed_is_filed_by_its_close(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    """FEAT-012: a resolved thread belongs to the period its close falls in."""
    owner = await digest_seeder.owner()
    closed_thread = await digest_seeder.thread(
        owner,
        status="closed",
        last_message_at=_at(3, 14),
        closed_at=_at(4, 17),
    )
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    items = await _items(digest_database)
    assert [(item["category"], item["target_id"]) for item in items] == [
        (DigestItemCategory.RESOLVED_THREAD.value, closed_thread)
    ]
    assert _instant(items[0]["occurred_at"]) == _at(4, 17)


async def test_a_thread_closed_in_an_earlier_period_is_not_refiled(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    owner = await digest_seeder.owner()
    await digest_seeder.thread(
        owner,
        status="closed",
        last_message_at=_at(4, 10),
        closed_at=_at(3, 17),
    )
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    assert await _digests(digest_database) == []
    assert await _items(digest_database) == []


async def test_a_legacy_closed_thread_falls_back_to_its_last_message_time(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    """A row closed before the close time existed carries no closedAt."""
    owner = await digest_seeder.owner()
    legacy_thread = await digest_seeder.thread(
        owner, status="closed", last_message_at=_at(4, 10)
    )
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    items = await _items(digest_database)
    assert [(item["category"], item["target_id"]) for item in items] == [
        (DigestItemCategory.RESOLVED_THREAD.value, legacy_thread)
    ]
    assert _instant(items[0]["occurred_at"]) == _at(4, 10)


async def test_pending_approvals_lead_oldest_first(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    owner = await digest_seeder.owner()
    thread = await digest_seeder.thread(owner, last_message_at=_at(4, 10))
    newest = await digest_seeder.action(
        owner, thread, status="proposed", created_at=_at(4, 12), executed_at=None
    )
    oldest = await digest_seeder.action(
        owner, thread, status="proposed", created_at=_at(4, 7), executed_at=None
    )
    middle = await digest_seeder.action(
        owner, thread, status="proposed", created_at=_at(4, 9), executed_at=None
    )
    await digest_seeder.approval(owner, newest, created_at=_at(4, 12))
    await digest_seeder.approval(owner, oldest, created_at=_at(4, 7))
    await digest_seeder.approval(owner, middle, created_at=_at(4, 9))
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    items = await _items(digest_database)
    approvals = [item for item in items if item["category"] == "pending_approval"]
    assert [item["target_id"] for item in approvals] == [oldest, middle, newest]


async def test_a_period_without_activity_builds_nothing(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    owner = await digest_seeder.owner()
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    assert await _digests(digest_database) == []
    assert await _items(digest_database) == []


async def test_quiet_hour_digest_is_held_and_released_after_the_window(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    owner = await digest_seeder.owner(quiet_start="22:00", quiet_end="07:00", time_zone="Etc/UTC")
    await digest_seeder.thread(owner, last_message_at=_at(4, 10))
    period_start = _at(4, 6)
    period_end = _at(5, 6)
    notification_clock.now = period_end

    await digest_jobs.handle_build(
        make_envelope(
            DIGEST_BUILD_TOPIC,
            {
                "userId": owner,
                "periodStart": period_start.isoformat(),
                "periodEnd": period_end.isoformat(),
            },
        )
    )

    digest = (await _digests(digest_database))[0]
    assert digest["state"] == DigestState.HELD.value
    assert digest["delivered_at"] is None
    assert len(scheduler.scheduled) == 1
    topic, envelope, delay = scheduler.scheduled[0]
    assert topic == DIGEST_RELEASE_TOPIC
    assert envelope.payload["digestId"] == digest["id"]
    assert int(delay) == 3600

    notification_clock.now = _at(5, 7)
    await digest_jobs.handle_release(envelope)

    digest = (await _digests(digest_database))[0]
    assert digest["state"] == DigestState.DELIVERED.value
    assert digest["delivered_at"] is not None


async def test_a_failed_build_leaves_no_items_and_can_be_rebuilt(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await digest_seeder.owner()
    thread = await digest_seeder.thread(owner, last_message_at=_at(4, 10))
    notification_clock.now = PERIOD_END

    async def fail_build(**_kwargs: object) -> None:
        raise RuntimeError("the digest source could not be read")

    monkeypatch.setattr(digest_jobs, "_collect_items", fail_build)
    with pytest.raises(RetryableJobError):
        await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    failed = await _digests(digest_database)
    assert len(failed) == 1
    assert failed[0]["state"] == DigestState.FAILED.value
    assert await _items(digest_database) == []

    monkeypatch.undo()
    await digest_jobs.handle_rebuild(
        make_envelope(
            DIGEST_REBUILD_TOPIC,
            {
                "digestId": failed[0]["id"],
                "userId": owner,
                "periodStart": PERIOD_START.isoformat(),
                "periodEnd": PERIOD_END.isoformat(),
                "reason": "retry",
            },
        )
    )

    rebuilt = await _digests(digest_database)
    assert len(rebuilt) == 1
    assert rebuilt[0]["id"] == failed[0]["id"]
    assert rebuilt[0]["state"] == DigestState.DELIVERED.value
    items = await _items(digest_database)
    assert [item["target_id"] for item in items] == [thread]


async def test_history_older_than_ninety_days_is_pruned(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    owner = await digest_seeder.owner()
    notification_clock.now = PERIOD_END
    old = await digest_seeder.digest(owner, period_end=PERIOD_END - timedelta(days=91))
    fresh = await digest_seeder.digest(owner, period_end=PERIOD_END - timedelta(days=89))
    await digest_seeder.digest_item(old, category="resolved_thread")
    await digest_seeder.digest_item(fresh, category="executed_action")

    removed = await digest_jobs.prune_expired(PERIOD_END)

    assert removed == 1
    remaining = await _digests(digest_database)
    assert [row["id"] for row in remaining] == [fresh]
    assert {item["digest_id"] for item in await _items(digest_database)} == {fresh}


async def test_schedule_queues_the_owner_whose_hour_arrived(
    digest_jobs: DigestJobs,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    due = await digest_seeder.owner(digest_hour=9, time_zone="Etc/UTC")
    later = await digest_seeder.owner(digest_hour=15, time_zone="Etc/UTC")
    await digest_seeder.thread(due, last_message_at=_at(4, 10))
    notification_clock.now = _at(5, 9, 5)

    await digest_jobs.handle_schedule(make_envelope(DIGEST_SCHEDULE_TOPIC, {}))

    builds = [entry for entry in scheduler.scheduled if entry[0] == DIGEST_BUILD_TOPIC]
    assert len(builds) == 1
    _topic, envelope, _delay = builds[0]
    assert envelope.payload["userId"] == due
    assert envelope.payload["userId"] != later
    assert envelope.payload["periodStart"] == _at(4, 9).isoformat()
    assert envelope.payload["periodEnd"] == _at(5, 9).isoformat()
    ticks = [entry for entry in scheduler.scheduled if entry[0] == DIGEST_SCHEDULE_TOPIC]
    assert len(ticks) == 1
    assert ticks[0][2] > 0

    # Once the period's digest exists, the next tick queues it no more.
    await digest_jobs.handle_build(envelope)
    scheduler.scheduled.clear()
    await digest_jobs.handle_schedule(make_envelope(DIGEST_SCHEDULE_TOPIC, {}))
    assert [
        entry for entry in scheduler.scheduled if entry[0] == DIGEST_BUILD_TOPIC
    ] == []


async def test_boot_seeds_the_hourly_tick_once(
    scheduler: FakeScheduler,
    notification_clock: MutableClock,
) -> None:
    notification_clock.now = _at(5, 9, 30)

    await enqueue_digest_tick(scheduler, now=notification_clock.now)
    await enqueue_digest_tick(scheduler, now=notification_clock.now)

    # Both boot paths publish the same queue member, so Redis keeps one tick.
    assert len(scheduler.scheduled) == 2
    first, second = scheduler.scheduled
    assert first[0] == DIGEST_SCHEDULE_TOPIC
    assert first[1].to_json() == second[1].to_json()
    assert first[1].occurred_at == _at(5, 9)
    assert first[1].payload == {"tickAt": _at(5, 9).isoformat()}


async def test_replaying_the_same_build_writes_one_digest(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
) -> None:
    owner = await digest_seeder.owner()
    await digest_seeder.thread(owner, last_message_at=_at(4, 10))
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(
        make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner), job_id="build-1")
    )
    await digest_jobs.handle_build(
        make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner), job_id="build-2")
    )

    assert len(await _digests(digest_database)) == 1
    assert len(await _items(digest_database)) == 1


def _delivery_jobs(scheduler: FakeScheduler) -> list[tuple[str, object, float]]:
    return [entry for entry in scheduler.scheduled if entry[0] == NOTIFICATION_DELIVERY_TOPIC]


async def test_a_built_digest_queues_one_owner_delivery(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    """FEAT-012: the digest is readable in the app, then delivered by channel."""
    owner = await digest_seeder.owner(channels="both")
    await digest_seeder.thread(owner, last_message_at=_at(4, 10))
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    digest = (await _digests(digest_database))[0]
    deliveries = _delivery_jobs(scheduler)
    assert len(deliveries) == 1
    topic, envelope, _delay = deliveries[0]
    assert topic == NOTIFICATION_DELIVERY_TOPIC
    assert envelope.payload == {
        "notificationId": f"digest:{digest['id']}",
        "kind": NotificationKind.DIGEST.value,
        "userId": owner,
        "digestId": digest["id"],
        "data": {"digestId": digest["id"], "route": "/digest"},
    }


async def test_a_held_digest_queues_delivery_only_after_release(
    digest_jobs: DigestJobs,
    digest_database,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    owner = await digest_seeder.owner(
        quiet_start="22:00", quiet_end="07:00", time_zone="Etc/UTC"
    )
    await digest_seeder.thread(owner, last_message_at=_at(4, 10))
    notification_clock.now = _at(5, 6)

    await digest_jobs.handle_build(
        make_envelope(
            DIGEST_BUILD_TOPIC,
            {
                "userId": owner,
                "periodStart": _at(4, 6).isoformat(),
                "periodEnd": _at(5, 6).isoformat(),
            },
        )
    )

    assert _delivery_jobs(scheduler) == []
    release = next(
        entry for entry in scheduler.scheduled if entry[0] == DIGEST_RELEASE_TOPIC
    )

    notification_clock.now = _at(5, 7)
    await digest_jobs.handle_release(release[1])

    digest = (await _digests(digest_database))[0]
    deliveries = _delivery_jobs(scheduler)
    assert len(deliveries) == 1
    assert deliveries[0][1].payload["digestId"] == digest["id"]


async def test_no_channels_queues_no_delivery(
    digest_jobs: DigestJobs,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    owner = await digest_seeder.owner(channels="none")
    await digest_seeder.thread(owner, last_message_at=_at(4, 10))
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    assert _delivery_jobs(scheduler) == []


async def test_an_empty_period_queues_no_delivery(
    digest_jobs: DigestJobs,
    digest_seeder: DigestSeeder,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    owner = await digest_seeder.owner()
    notification_clock.now = PERIOD_END

    await digest_jobs.handle_build(make_envelope(DIGEST_BUILD_TOPIC, _build_payload(owner)))

    assert _delivery_jobs(scheduler) == []
