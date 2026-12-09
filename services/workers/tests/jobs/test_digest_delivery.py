"""Digest delivery over push and email (FEAT-012, Screen 27, NFR-004).

The digest builder leaves the digest readable in the app; this job applies the
owner's channels and quiet window and sends only the /digest link. A failed or
empty build sends nothing, and a provider failure is retried without touching the
digest state.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from conftest import (
    NOTIFICATION_DIGESTS,
    DigestSeeder,
    FakeEmailClient,
    FakePushClient,
    FakeScheduler,
    MutableClock,
    NotificationSeeder,
    make_envelope,
)
from sqlalchemy import select

from workers.idempotency import EffectKeyGuard
from workers.jobs.digests import DIGEST_BUILD_TOPIC
from workers.jobs.notifications import (
    NOTIFICATION_DELIVERY_TOPIC,
    DeliveryChannel,
    DeliveryReason,
    DeliveryStatus,
    DeliveryUnavailable,
    NotificationJobs,
    NotificationJobSettings,
    NotificationKind,
)
from workers.retry import RetryableJobError, TerminalJobError

BERLIN_NIGHT = datetime(2027, 1, 4, 22, 30, tzinfo=UTC)
BERLIN_MORNING = datetime(2027, 1, 5, 6, 0, tzinfo=UTC)


def _payload(user_id: str, digest_id: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "notificationId": f"digest:{digest_id}",
        "kind": NotificationKind.DIGEST.value,
        "userId": user_id,
        "digestId": digest_id,
        "data": {"digestId": digest_id, "route": "/digest"},
    }
    payload.update(overrides)
    return payload


async def test_a_digest_reaches_the_push_channel_with_the_digest_route(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(channels="push")
    digest_id = await notification_seeder.digest(user_id)

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id))
    )

    assert email_client.messages == []
    assert len(push_client.messages) == 1
    message = push_client.messages[0]
    assert message.user_id == user_id
    assert message.data["route"] == "/digest"
    assert message.data["digestId"] == digest_id
    assert message.data["link"].endswith("/digest")
    assert receipts[-1].status is DeliveryStatus.SENT
    assert receipts[-1].channel is DeliveryChannel.PUSH


async def test_email_carries_the_digest_link(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
) -> None:
    user_id = await notification_seeder.owner(
        channels="email", email="dana@example.test"
    )
    digest_id = await notification_seeder.digest(user_id)

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id))
    )

    assert push_client.messages == []
    assert len(email_client.messages) == 1
    message = email_client.messages[0]
    assert message.to == "dana@example.test"
    assert "/digest" in message.text


async def test_both_falls_back_to_email_when_push_is_denied(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
) -> None:
    """FEAT-012: a denied push permission falls back to the allowed email."""
    user_id = await notification_seeder.owner(channels="both")
    digest_id = await notification_seeder.digest(user_id)
    push_client.error = DeliveryUnavailable("push permission is denied")

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id))
    )

    assert len(email_client.messages) == 1
    assert "/digest" in email_client.messages[0].text


async def test_no_allowed_channel_sends_nothing(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(channels="none")
    digest_id = await notification_seeder.digest(user_id)

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id))
    )

    assert push_client.messages == []
    assert email_client.messages == []
    assert receipts[-1].status is DeliveryStatus.SUPPRESSED
    assert receipts[-1].reason is DeliveryReason.CHANNELS_OFF


async def test_an_empty_digest_is_never_delivered(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner()
    digest_id = await notification_seeder.digest(user_id, items=0)

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id))
    )

    assert push_client.messages == []
    assert email_client.messages == []
    assert receipts[-1].reason is DeliveryReason.DIGEST_EMPTY


async def test_a_failed_build_is_never_sent_or_flipped_to_delivered(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner()
    digest_id = await notification_seeder.digest(user_id, state="failed", items=0)

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id))
    )

    assert push_client.messages == []
    assert email_client.messages == []
    assert receipts[-1].reason is DeliveryReason.DIGEST_FAILED


async def test_a_quiet_hour_digest_waits_for_the_window_to_end(
    notification_jobs: NotificationJobs,
    notification_database,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    scheduler: FakeScheduler,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(
        time_zone="Europe/Berlin", quiet_start="22:00", quiet_end="07:00"
    )
    digest_id = await notification_seeder.digest(user_id, state="held")
    notification_clock.now = BERLIN_NIGHT
    envelope = make_envelope(
        NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id)
    )

    await notification_jobs.handle_delivery(envelope)

    assert push_client.messages == []
    assert len(scheduler.scheduled) == 1
    topic, scheduled, _delay = scheduler.scheduled[0]
    assert topic == NOTIFICATION_DELIVERY_TOPIC
    assert scheduled.payload == envelope.payload
    assert receipts[-1].status is DeliveryStatus.HELD
    assert receipts[-1].reason is DeliveryReason.QUIET_HOURS

    notification_clock.now = BERLIN_MORNING
    await notification_jobs.handle_delivery(envelope)
    assert len(push_client.messages) == 1
    async with notification_database.session_scope() as session:
        state = (
            await session.execute(
                select(NOTIFICATION_DIGESTS.c.state).where(
                    NOTIFICATION_DIGESTS.c.id == digest_id
                )
            )
        ).scalar_one()
    assert state == "delivered"


async def test_a_provider_failure_is_retried_without_failing_the_digest(
    notification_jobs: NotificationJobs,
    notification_database,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner()
    digest_id = await notification_seeder.digest(user_id)
    envelope = make_envelope(
        NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id)
    )
    push_client.error = DeliveryUnavailable("push is down")

    with pytest.raises(RetryableJobError):
        await notification_jobs.handle_delivery(envelope)
    assert receipts[-1].status is DeliveryStatus.FAILED
    async with notification_database.session_scope() as session:
        state = (
            await session.execute(
                select(NOTIFICATION_DIGESTS.c.state).where(
                    NOTIFICATION_DIGESTS.c.id == digest_id
                )
            )
        ).scalar_one()
    assert state == "delivered"

    push_client.error = None
    await notification_jobs.handle_delivery(envelope)
    assert len(push_client.messages) == 1


async def test_a_duplicate_digest_notification_sends_once(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
) -> None:
    user_id = await notification_seeder.owner()
    digest_id = await notification_seeder.digest(user_id)
    envelope = make_envelope(
        NOTIFICATION_DELIVERY_TOPIC, _payload(user_id, digest_id)
    )

    await notification_jobs.handle_delivery(envelope)
    await notification_jobs.handle_delivery(envelope)

    assert len(push_client.messages) == 1


async def test_a_digest_must_be_named(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
) -> None:
    user_id = await notification_seeder.owner()

    with pytest.raises(TerminalJobError):
        await notification_jobs.handle_delivery(
            make_envelope(
                NOTIFICATION_DELIVERY_TOPIC,
                _payload(user_id, "digest-missing", digestId=None),
            )
        )
    assert push_client.messages == []


async def test_a_digest_belonging_to_another_owner_is_terminal(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
) -> None:
    owner = await notification_seeder.owner()
    other = await notification_seeder.owner()
    digest_id = await notification_seeder.digest(other)

    with pytest.raises(TerminalJobError):
        await notification_jobs.handle_delivery(
            make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(owner, digest_id))
        )
    assert push_client.messages == []


async def test_the_builder_handoff_delivers_the_owner_digest(
    digest_jobs,
    digest_database,
    digest_seeder: DigestSeeder,
    fake_redis,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    """The build publishes the job; the notification worker sends it (FEAT-012)."""
    owner = await digest_seeder.owner(channels="push")
    await digest_seeder.thread(owner, last_message_at=datetime(2026, 12, 4, 10, tzinfo=UTC))
    notification_clock.now = datetime(2026, 12, 5, 9, tzinfo=UTC)

    await digest_jobs.handle_build(
        make_envelope(
            DIGEST_BUILD_TOPIC,
            {
                "userId": owner,
                "periodStart": datetime(2026, 12, 4, 9, tzinfo=UTC).isoformat(),
                "periodEnd": notification_clock.now.isoformat(),
            },
        )
    )

    delivery = next(
        entry
        for entry in scheduler.scheduled
        if entry[0] == NOTIFICATION_DELIVERY_TOPIC
    )
    jobs = NotificationJobs(
        settings=NotificationJobSettings(),
        database=digest_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        push=push_client,
        email=email_client,
        receipt_sink=receipts.append,
        clock=notification_clock,
    )

    await jobs.handle_delivery(delivery[1])

    assert email_client.messages == []
    assert len(push_client.messages) == 1
    assert push_client.messages[0].data["route"] == "/digest"
    assert receipts[-1].status is DeliveryStatus.SENT
