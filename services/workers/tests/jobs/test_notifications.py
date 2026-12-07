"""Notification job behavior: invite, push, email, quiet hours, retries, receipts.

FEAT-003, NFR-004, and ``docs/Umbra/architecture.md`` (Notification Service).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from email.message import Message

import httpx
import pytest
from conftest import (
    FakeEmailClient,
    FakePushClient,
    FakeScheduler,
    MutableClock,
    NotificationSeeder,
    make_envelope,
)

from workers.adapters import FcmPushClient, SmtpEmailClient, StaticTokenProvider
from workers.idempotency import EffectKeyGuard
from workers.jobs.notifications import (
    NOTIFICATION_DELIVERY_TOPIC,
    DeliveryChannel,
    DeliveryReason,
    DeliveryRejected,
    DeliveryStatus,
    DeliveryUnavailable,
    NotificationJobs,
    NotificationJobSettings,
    NotificationKind,
)
from workers.retry import RetryableJobError, TerminalJobError

BERLIN_NIGHT = datetime(2027, 1, 4, 22, 30, tzinfo=UTC)
BERLIN_MORNING = datetime(2027, 1, 5, 6, 0, tzinfo=UTC)


def _payload(user_id: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "notificationId": "notification-1",
        "kind": NotificationKind.FRIEND_REQUEST.value,
        "userId": user_id,
    }
    payload.update(overrides)
    return payload


def _invite(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "notificationId": "invite-1",
        "kind": NotificationKind.INVITE.value,
        "userId": "owner-1",
        "emailTo": "friend@example.test",
        "variables": {
            "inviter": "Dana Whitfield",
            "link": "https://app.umbra.test/invite/single-use-token",
        },
    }
    payload.update(overrides)
    return payload


# -- Invite (FEAT-003, Flow 2) ------------------------------------------------


async def test_invite_email_carries_the_single_use_link(
    notification_jobs: NotificationJobs,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _invite())
    )

    assert len(email_client.messages) == 1
    message = email_client.messages[0]
    assert message.to == "friend@example.test"
    assert message.subject == "You're invited to Umbra"
    assert "Dana Whitfield" in message.text
    assert "https://app.umbra.test/invite/single-use-token" in message.text
    assert "works once" in message.text
    assert "seven days" in message.text
    assert receipts[0].status is DeliveryStatus.SENT
    assert receipts[0].channel is DeliveryChannel.EMAIL
    assert receipts[0].provider_message_id == "email-receipt"


async def test_invite_ignores_the_inviter_channels_and_quiet_hours(
    notification_database,
    fake_redis,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    scheduler: FakeScheduler,
    receipts: list,
    notification_seeder: NotificationSeeder,
) -> None:
    user_id = await notification_seeder.owner(
        channels="none", quiet_start="22:00", quiet_end="07:00", time_zone="Europe/Berlin"
    )
    notification_clock.now = BERLIN_NIGHT
    jobs = NotificationJobs(
        settings=NotificationJobSettings(),
        database=notification_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        push=push_client,
        email=email_client,
        receipt_sink=receipts.append,
        clock=notification_clock,
    )

    await jobs.handle_delivery(
        make_envelope(
            NOTIFICATION_DELIVERY_TOPIC,
            _invite(userId=user_id, notificationId="invite-2"),
        )
    )

    assert len(email_client.messages) == 1
    assert push_client.messages == []
    assert scheduler.scheduled == []
    assert receipts[0].status is DeliveryStatus.SENT


class _RecordingSmtp:
    """One SMTP connection that records the delivered message."""

    def __init__(self, sent: list[Message]) -> None:
        self._sent = sent

    def starttls(self) -> None:
        return None

    def login(self, _username: str, _password: str) -> None:
        return None

    def send_message(self, message: Message) -> None:
        self._sent.append(message)

    def quit(self) -> None:
        return None


async def test_an_invite_job_sends_through_the_smtp_adapter(
    notification_database,
    fake_redis,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    sent: list[Message] = []
    jobs = NotificationJobs(
        settings=NotificationJobSettings(),
        database=notification_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        email=SmtpEmailClient(
            "smtp://mailer.test:587",
            sender="no-reply@umbra.test",
            smtp_factory=lambda *_args: _RecordingSmtp(sent),
        ),
        receipt_sink=lambda _receipt: None,
        clock=notification_clock,
    )

    await jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _invite())
    )

    assert len(sent) == 1
    assert sent[0]["To"] == "friend@example.test"


async def test_a_push_job_sends_through_the_fcm_adapter(
    notification_database,
    notification_seeder: NotificationSeeder,
    fake_redis,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    requests: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"name": "projects/umbra-test/messages/1"})

    user_id = await notification_seeder.owner(channels="push")
    jobs = NotificationJobs(
        settings=NotificationJobSettings(),
        database=notification_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        push=FcmPushClient(
            project_id="umbra-test",
            token_provider=StaticTokenProvider("access-token"),
            endpoint="https://fcm.test",
            transport=httpx.MockTransport(record),
        ),
        receipt_sink=lambda _receipt: None,
        clock=notification_clock,
    )

    await jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    assert len(requests) == 1
    assert str(requests[0].url).endswith(
        "/v1/projects/umbra-test/messages:send"
    )


async def test_a_push_failure_logs_no_device_token_or_copy(
    notification_database,
    notification_seeder: NotificationSeeder,
    fake_redis,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
    caplog,
) -> None:
    caplog.set_level(logging.INFO, logger="workers.notifications")
    user_id = await notification_seeder.owner(channels="push")
    jobs = NotificationJobs(
        settings=NotificationJobSettings(),
        database=notification_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        push=FcmPushClient(
            project_id="umbra-test",
            token_provider=StaticTokenProvider("access-token"),
            endpoint="https://fcm.test",
            transport=httpx.MockTransport(lambda _request: httpx.Response(400)),
        ),
        receipt_sink=lambda _receipt: None,
        clock=notification_clock,
    )

    with pytest.raises(TerminalJobError):
        await jobs.handle_delivery(
            make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
        )

    assert user_id not in caplog.text
    assert "access-token" not in caplog.text
    assert "open umbra to see who is asking" not in caplog.text.lower()


# -- Preference-aware owner notices ------------------------------------------


async def test_push_preference_sends_push_only(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
) -> None:
    user_id = await notification_seeder.owner(channels="push")

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    assert len(push_client.messages) == 1
    assert push_client.messages[0].user_id == user_id
    assert email_client.messages == []


async def test_email_preference_uses_the_owner_address(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
) -> None:
    user_id = await notification_seeder.owner(
        channels="email", email="dana@example.test"
    )

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    assert push_client.messages == []
    assert len(email_client.messages) == 1
    assert email_client.messages[0].to == "dana@example.test"


async def test_both_falls_back_to_email_when_push_fails(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(channels="both")
    push_client.error = DeliveryUnavailable("push is down")

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    assert [(receipt.channel, receipt.status) for receipt in receipts] == [
        (DeliveryChannel.PUSH, DeliveryStatus.FAILED),
        (DeliveryChannel.EMAIL, DeliveryStatus.SENT),
    ]
    assert len(email_client.messages) == 1


async def test_channels_off_suppresses_delivery(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(channels="none")

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    assert push_client.messages == []
    assert email_client.messages == []
    assert receipts[0].status is DeliveryStatus.SUPPRESSED
    assert receipts[0].reason is DeliveryReason.CHANNELS_OFF


async def test_a_missing_preference_keeps_the_conservative_push_default(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
) -> None:
    user_id = await notification_seeder.user()

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    assert len(push_client.messages) == 1
    assert email_client.messages == []


# -- Quiet hours --------------------------------------------------------------


async def test_quiet_hours_defer_the_notice_to_the_window_end(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    scheduler: FakeScheduler,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(
        time_zone="Europe/Berlin", quiet_start="22:00", quiet_end="07:00"
    )
    notification_clock.now = BERLIN_NIGHT
    envelope = make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))

    await notification_jobs.handle_delivery(envelope)

    assert push_client.messages == []
    assert len(scheduler.scheduled) == 1
    topic, scheduled, delay = scheduler.scheduled[0]
    assert topic == NOTIFICATION_DELIVERY_TOPIC
    assert scheduled.payload == envelope.payload
    assert delay == pytest.approx(7.5 * 3600)
    assert receipts[0].status is DeliveryStatus.HELD
    assert receipts[0].reason is DeliveryReason.QUIET_HOURS
    assert receipts[0].deliver_after == BERLIN_MORNING

    notification_clock.now = BERLIN_MORNING
    await notification_jobs.handle_delivery(envelope)
    assert len(push_client.messages) == 1


async def test_quiet_hours_follow_the_owner_stored_zone(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    scheduler: FakeScheduler,
) -> None:
    user_id = await notification_seeder.owner(
        time_zone="America/New_York", quiet_start="22:00", quiet_end="07:00"
    )
    notification_clock.now = BERLIN_NIGHT

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    # The same instant is 17:30 in New York, outside the quiet window.
    assert scheduler.scheduled == []
    assert len(push_client.messages) == 1


async def test_approval_prompt_bypasses_quiet_hours(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    scheduler: FakeScheduler,
) -> None:
    user_id = await notification_seeder.owner(
        time_zone="Europe/Berlin", quiet_start="22:00", quiet_end="07:00"
    )
    notification_clock.now = BERLIN_NIGHT

    await notification_jobs.handle_delivery(
        make_envelope(
            NOTIFICATION_DELIVERY_TOPIC,
            _payload(user_id, kind=NotificationKind.APPROVAL_PROMPT.value),
        )
    )

    assert scheduler.scheduled == []
    assert len(push_client.messages) == 1


async def test_equal_quiet_bounds_apply_no_window(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    scheduler: FakeScheduler,
) -> None:
    user_id = await notification_seeder.owner(
        time_zone="Europe/Berlin", quiet_start="23:30", quiet_end="23:30"
    )
    notification_clock.now = BERLIN_NIGHT

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    assert scheduler.scheduled == []
    assert len(push_client.messages) == 1


async def test_a_failed_deferral_is_retried(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> None:
    user_id = await notification_seeder.owner(
        time_zone="Europe/Berlin", quiet_start="22:00", quiet_end="07:00"
    )
    notification_clock.now = BERLIN_NIGHT
    scheduler.error = RuntimeError("redis is down")

    with pytest.raises(RetryableJobError):
        await notification_jobs.handle_delivery(
            make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
        )


# -- Retries, idempotency, and receipts --------------------------------------


async def test_a_provider_failure_is_retryable_and_releases_the_claim(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(channels="push")
    envelope = make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    push_client.error = DeliveryUnavailable("push is down")

    with pytest.raises(RetryableJobError):
        await notification_jobs.handle_delivery(envelope)
    assert receipts[-1].status is DeliveryStatus.FAILED
    assert receipts[-1].reason is DeliveryReason.DELIVERY_FAILED

    push_client.error = None
    await notification_jobs.handle_delivery(envelope)
    assert len(push_client.messages) == 1


async def test_a_provider_rejection_is_terminal(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(channels="push")
    envelope = make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    push_client.error = DeliveryRejected("device is gone")

    with pytest.raises(TerminalJobError):
        await notification_jobs.handle_delivery(envelope)
    assert receipts[-1].reason is DeliveryReason.DELIVERY_REJECTED

    # The effect key is settled, so a redelivery sends nothing further.
    await notification_jobs.handle_delivery(envelope)
    assert len(receipts) == 1


async def test_a_duplicate_notification_sends_once(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    push_client: FakePushClient,
) -> None:
    user_id = await notification_seeder.owner(channels="push")
    envelope = make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))

    await notification_jobs.handle_delivery(envelope)
    await notification_jobs.handle_delivery(envelope)

    assert len(push_client.messages) == 1


async def test_an_invalid_payload_is_terminal(
    notification_jobs: NotificationJobs,
    push_client: FakePushClient,
) -> None:
    with pytest.raises(TerminalJobError):
        await notification_jobs.handle_delivery(
            make_envelope(
                NOTIFICATION_DELIVERY_TOPIC,
                {
                    "notificationId": "notification-1",
                    "kind": "friend_request",
                },
            )
        )
    assert push_client.messages == []


async def test_missing_template_variables_are_terminal(
    notification_jobs: NotificationJobs,
    email_client: FakeEmailClient,
) -> None:
    with pytest.raises(TerminalJobError):
        await notification_jobs.handle_delivery(
            make_envelope(
                NOTIFICATION_DELIVERY_TOPIC,
                _invite(variables={"inviter": "Dana Whitfield"}),
            )
        )
    assert email_client.messages == []


async def test_an_invite_needs_a_destination(
    notification_jobs: NotificationJobs,
    email_client: FakeEmailClient,
) -> None:
    with pytest.raises(TerminalJobError):
        await notification_jobs.handle_delivery(
            make_envelope(
                NOTIFICATION_DELIVERY_TOPIC,
                _invite(emailTo=None),
            )
        )
    assert email_client.messages == []


async def test_receipts_carry_no_recipient_or_copy(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    email_client: FakeEmailClient,
    receipts: list,
) -> None:
    user_id = await notification_seeder.owner(
        channels="email", email="dana@example.test"
    )

    await notification_jobs.handle_delivery(
        make_envelope(NOTIFICATION_DELIVERY_TOPIC, _payload(user_id))
    )

    rendered = repr(receipts[0])
    assert "dana@example.test" not in rendered
    assert "Open Umbra" not in rendered
    assert receipts[0].user_id == user_id


# -- Action notices (FEAT-006, FEAT-007) --------------------------------------


async def test_action_authentication_bypasses_quiet_hours(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    scheduler: FakeScheduler,
) -> None:
    """A challenged payment expires, so its prompt is not held for quiet hours."""
    user_id = await notification_seeder.owner(
        time_zone="Europe/Berlin", quiet_start="22:00", quiet_end="07:00"
    )
    notification_clock.now = BERLIN_NIGHT

    await notification_jobs.handle_delivery(
        make_envelope(
            NOTIFICATION_DELIVERY_TOPIC,
            _payload(user_id, kind=NotificationKind.ACTION_AUTHENTICATION.value),
        )
    )

    assert scheduler.scheduled == []
    assert len(push_client.messages) == 1
    assert "confirm" in push_client.messages[0].body.lower()


async def test_an_action_failure_notice_uses_its_own_copy(
    notification_jobs: NotificationJobs,
    notification_seeder: NotificationSeeder,
    notification_clock: MutableClock,
    push_client: FakePushClient,
) -> None:
    """FEAT-006: the failure notice tells the owner the action could not finish."""
    user_id = await notification_seeder.owner()
    notification_clock.now = datetime(2027, 1, 5, 12, 0, tzinfo=UTC)

    await notification_jobs.handle_delivery(
        make_envelope(
            NOTIFICATION_DELIVERY_TOPIC,
            _payload(user_id, kind=NotificationKind.ACTION_FAILED.value),
        )
    )

    assert len(push_client.messages) == 1
    assert push_client.messages[0].title == "An action could not finish"
    assert "nothing more will happen" not in push_client.messages[0].body
