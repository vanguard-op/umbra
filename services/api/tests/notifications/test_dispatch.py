"""Dispatch, quiet-hours handling, fallback, and delivery records (FEAT-003, NFR-004)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from app.notifications.clients import EmailMessage, PushMessage
from app.notifications.config import NotificationSettings
from app.notifications.dispatch import (
    DeliveryChannel,
    DeliveryReason,
    DeliveryStatus,
    Notification,
    NotificationDispatcher,
    NotificationKind,
)
from app.persistence.models.enums import NotificationChannel
from app.persistence.models.notifications import NotificationPreference

NOW = datetime(2027, 1, 4, 12, 0, tzinfo=UTC)


class FakePushClient:
    def __init__(self, *, error: Exception | None = None, delay: float = 0.0) -> None:
        self.error = error
        self.delay = delay
        self.messages: list[PushMessage] = []

    async def send(self, message: PushMessage) -> str:
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error is not None:
            raise self.error
        self.messages.append(message)
        return "push-receipt"


class FakeEmailClient:
    def __init__(self, *, error: Exception | None = None, delay: float = 0.0) -> None:
        self.error = error
        self.delay = delay
        self.messages: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> str:
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error is not None:
            raise self.error
        self.messages.append(message)
        return "email-receipt"


def _notification(
    *, urgent: bool = False, email_to: str | None = "jonas@example.test"
) -> Notification:
    return Notification(
        kind=NotificationKind.FRIEND_REQUEST,
        user_id="user-1",
        title="Dana sent you a friend request",
        body="Open Umbra to decide whether your shadows may speak.",
        data={"friendshipId": "friendship-1"},
        email_to=email_to,
        urgent=urgent,
    )


def _preference(
    *,
    channels: NotificationChannel = NotificationChannel.PUSH,
    quiet_start: str | None = None,
    quiet_end: str | None = None,
) -> NotificationPreference:
    return NotificationPreference(
        user_id="user-1",
        digest_hour=9,
        channels=channels,
        quiet_start=quiet_start,
        quiet_end=quiet_end,
    )


def _dispatcher(
    *,
    push=None,
    email=None,
    settings: NotificationSettings | None = None,
    now: datetime = NOW,
) -> NotificationDispatcher:
    return NotificationDispatcher(
        settings=settings or NotificationSettings(_env_file=None),
        push=push,
        email=email,
        clock=lambda: now,
    )


async def test_push_preference_uses_only_push() -> None:
    push = FakePushClient()
    email = FakeEmailClient()

    records = await _dispatcher(push=push, email=email).dispatch(
        _notification(),
        preference=_preference(),
        time_zone="Etc/UTC",
    )

    assert [record.channel for record in records] == [DeliveryChannel.PUSH]
    assert records[0].status is DeliveryStatus.SENT
    assert records[0].provider_message_id == "push-receipt"
    assert len(push.messages) == 1
    assert email.messages == []


async def test_email_preference_uses_only_email() -> None:
    push = FakePushClient()
    email = FakeEmailClient()

    records = await _dispatcher(push=push, email=email).dispatch(
        _notification(),
        preference=_preference(channels=NotificationChannel.EMAIL),
        time_zone="Etc/UTC",
    )

    assert [record.channel for record in records] == [DeliveryChannel.EMAIL]
    assert records[0].status is DeliveryStatus.SENT
    assert push.messages == []
    assert len(email.messages) == 1


async def test_both_does_not_duplicate_a_successful_push() -> None:
    push = FakePushClient()
    email = FakeEmailClient()

    records = await _dispatcher(push=push, email=email).dispatch(
        _notification(),
        preference=_preference(channels=NotificationChannel.BOTH),
        time_zone="Etc/UTC",
    )

    assert [record.status for record in records] == [DeliveryStatus.SENT]
    assert [record.channel for record in records] == [DeliveryChannel.PUSH]
    assert email.messages == []


async def test_both_falls_back_to_email_when_push_fails() -> None:
    push = FakePushClient(error=RuntimeError("provider refused"))
    email = FakeEmailClient()

    records = await _dispatcher(push=push, email=email).dispatch(
        _notification(),
        preference=_preference(channels=NotificationChannel.BOTH),
        time_zone="Etc/UTC",
    )

    assert [(record.channel, record.status) for record in records] == [
        (DeliveryChannel.PUSH, DeliveryStatus.FAILED),
        (DeliveryChannel.EMAIL, DeliveryStatus.SENT),
    ]
    assert records[0].reason is DeliveryReason.DELIVERY_FAILED
    assert len(email.messages) == 1


async def test_channels_off_suppresses_delivery() -> None:
    push = FakePushClient()
    email = FakeEmailClient()

    records = await _dispatcher(push=push, email=email).dispatch(
        _notification(),
        preference=_preference(channels=NotificationChannel.NONE),
        time_zone="Etc/UTC",
    )

    assert len(records) == 1
    assert records[0].channel is None
    assert records[0].status is DeliveryStatus.SUPPRESSED
    assert records[0].reason is DeliveryReason.CHANNELS_OFF
    assert push.messages == []
    assert email.messages == []


async def test_quiet_hours_hold_a_non_urgent_notification() -> None:
    push = FakePushClient()

    # 22:30 UTC is 23:30 in the owner's Berlin zone.
    records = await _dispatcher(push=push, now=datetime(2027, 1, 4, 22, 30, tzinfo=UTC)).dispatch(
        _notification(),
        preference=_preference(quiet_start="22:00", quiet_end="07:00"),
        time_zone="Europe/Berlin",
    )

    assert records[0].status is DeliveryStatus.HELD
    assert records[0].reason is DeliveryReason.QUIET_HOURS
    assert push.messages == []


async def test_quiet_hours_follow_the_owner_stored_zone() -> None:
    push = FakePushClient()

    # The same instant is 23:30 in Berlin but 17:30 in New York.
    records = await _dispatcher(push=push, now=datetime(2027, 1, 4, 22, 30, tzinfo=UTC)).dispatch(
        _notification(),
        preference=_preference(quiet_start="22:00", quiet_end="07:00"),
        time_zone="America/New_York",
    )

    assert records[0].status is DeliveryStatus.SENT
    assert len(push.messages) == 1


async def test_approval_prompt_bypasses_quiet_hours() -> None:
    push = FakePushClient()

    records = await _dispatcher(push=push, now=datetime(2027, 1, 4, 22, 30, tzinfo=UTC)).dispatch(
        _notification(urgent=True),
        preference=_preference(quiet_start="22:00", quiet_end="07:00"),
        time_zone="Europe/Berlin",
    )

    assert records[0].status is DeliveryStatus.SENT
    assert len(push.messages) == 1


async def test_security_notice_bypasses_quiet_hours() -> None:
    push = FakePushClient()
    notice = Notification(
        kind=NotificationKind.SECURITY_NOTICE,
        user_id="user-1",
        title="A new sign-in was approved",
        body="If this was not you, review your active sessions.",
    )

    records = await _dispatcher(push=push, now=datetime(2027, 1, 4, 22, 30, tzinfo=UTC)).dispatch(
        notice,
        preference=_preference(quiet_start="22:00", quiet_end="07:00"),
        time_zone="Europe/Berlin",
    )

    assert records[0].status is DeliveryStatus.SENT
    assert len(push.messages) == 1


async def test_missing_channel_client_is_a_recorded_failure() -> None:
    records = await _dispatcher().dispatch(
        _notification(),
        preference=_preference(),
        time_zone="Etc/UTC",
    )

    assert records[0].status is DeliveryStatus.FAILED
    assert records[0].reason is DeliveryReason.CLIENT_UNAVAILABLE


async def test_email_without_an_address_is_a_recorded_failure() -> None:
    email = FakeEmailClient()

    records = await _dispatcher(email=email).dispatch(
        _notification(email_to=None),
        preference=_preference(channels=NotificationChannel.EMAIL),
        time_zone="Etc/UTC",
    )

    assert records[0].status is DeliveryStatus.FAILED
    assert records[0].reason is DeliveryReason.NO_DESTINATION
    assert email.messages == []


async def test_a_slow_push_client_times_out_within_the_nfr_budget() -> None:
    push = FakePushClient(delay=0.5)
    settings = NotificationSettings(_env_file=None, push_timeout_seconds=0.1)

    records = await _dispatcher(push=push, settings=settings).dispatch(
        _notification(),
        preference=_preference(),
        time_zone="Etc/UTC",
    )

    assert records[0].status is DeliveryStatus.FAILED
    assert records[0].reason is DeliveryReason.TIMEOUT


async def test_delivery_records_carry_no_personal_data() -> None:
    email = FakeEmailClient()

    records = await _dispatcher(email=email).dispatch(
        _notification(),
        preference=_preference(channels=NotificationChannel.EMAIL),
        time_zone="Etc/UTC",
    )

    rendered = repr(records[0])
    assert "jonas@example.test" not in rendered
    assert "Dana sent you a friend request" not in rendered
    assert "Open Umbra" not in rendered
    assert records[0].user_id == "user-1"


@pytest.mark.parametrize(
    "channels",
    [NotificationChannel.PUSH, NotificationChannel.EMAIL, NotificationChannel.BOTH],
)
async def test_no_client_ever_raises_to_the_caller(channels: NotificationChannel) -> None:
    push = FakePushClient(error=RuntimeError("push down"))
    email = FakeEmailClient(error=RuntimeError("smtp down"))

    records = await _dispatcher(push=push, email=email).dispatch(
        _notification(),
        preference=_preference(channels=channels),
        time_zone="Etc/UTC",
    )

    assert records
    assert all(record.status is DeliveryStatus.FAILED for record in records)
