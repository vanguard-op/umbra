"""Invite delivery through the transactional email boundary (FEAT-003; Flow 2, Screen 11)."""

from __future__ import annotations

from datetime import UTC, datetime

from app.notifications.clients import EmailMessage
from app.notifications.config import NotificationSettings
from app.notifications.dispatch import (
    DeliveryChannel,
    DeliveryReason,
    DeliveryStatus,
    NotificationDispatcher,
)
from app.notifications.service import NotificationService


class FakeEmailClient:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.messages: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> str:
        if self.error is not None:
            raise self.error
        self.messages.append(message)
        return "email-receipt"


def _service(
    database, email: FakeEmailClient, *, template: str | None = None
) -> NotificationService:
    overrides = {} if template is None else {"invite_link_template": template}
    settings = NotificationSettings(_env_file=None, **overrides)
    dispatcher = NotificationDispatcher(
        settings=settings,
        email=email,
        clock=lambda: datetime(2027, 1, 4, 12, 0, tzinfo=UTC),
    )
    return NotificationService(database=database, dispatcher=dispatcher, settings=settings)


async def test_invite_email_carries_the_single_use_link(database) -> None:
    email = FakeEmailClient()
    service = _service(
        database, email, template="https://app.umbra.test/invite/{token}"
    )

    record = await service.send_invite_email(
        inviter_id="owner-1",
        inviter_display_name="Dana Whitfield",
        invitee_email="jonas@example.test",
        invite_token="single-use-token",
    )

    assert record.notification.value == "invite"
    assert record.channel is DeliveryChannel.EMAIL
    assert record.status is DeliveryStatus.SENT
    assert record.provider_message_id == "email-receipt"
    assert len(email.messages) == 1
    message = email.messages[0]
    assert message.to == "jonas@example.test"
    assert message.subject == "You're invited to Umbra"
    assert "Dana Whitfield" in message.text
    assert "https://app.umbra.test/invite/single-use-token" in message.text
    assert "seven days" in message.text
    assert "works once" in message.text


async def test_invite_link_token_is_url_encoded(database) -> None:
    email = FakeEmailClient()
    service = _service(
        database, email, template="https://app.umbra.test/invite/{token}"
    )

    await service.send_invite_email(
        inviter_id="owner-1",
        inviter_display_name="Dana Whitfield",
        invitee_email="jonas@example.test",
        invite_token="a/b?c",
    )

    assert "https://app.umbra.test/invite/a%2Fb%3Fc" in email.messages[0].text


async def test_invite_provider_failure_is_a_record_not_an_exception(database) -> None:
    email = FakeEmailClient(error=RuntimeError("smtp refused"))
    service = _service(database, email)

    record = await service.send_invite_email(
        inviter_id="owner-1",
        inviter_display_name="Dana Whitfield",
        invitee_email="jonas@example.test",
        invite_token="single-use-token",
    )

    assert record.status is DeliveryStatus.FAILED
    assert record.reason is DeliveryReason.DELIVERY_FAILED
    assert email.messages == []


async def test_invite_email_needs_a_configured_transport(database) -> None:
    settings = NotificationSettings(_env_file=None)
    dispatcher = NotificationDispatcher(
        settings=settings,
        email=None,
        clock=lambda: datetime(2027, 1, 4, 12, 0, tzinfo=UTC),
    )
    service = NotificationService(
        database=database, dispatcher=dispatcher, settings=settings
    )

    record = await service.send_invite_email(
        inviter_id="owner-1",
        inviter_display_name="Dana Whitfield",
        invitee_email="jonas@example.test",
        invite_token="single-use-token",
    )

    assert record.status is DeliveryStatus.FAILED
    assert record.reason is DeliveryReason.CLIENT_UNAVAILABLE
