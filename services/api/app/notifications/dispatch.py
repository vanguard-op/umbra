"""Push and email dispatch with delivery records (FEAT-003, FEAT-012, NFR-004).

The dispatcher is the only place a notification leaves the process. It applies
the owner's channel preference, holds a non-urgent notification during quiet
hours, falls back from push to email when the owner allows both, and returns one
delivery record per attempt so the caller can report a receipt without reading a
provider response.

An approval prompt is urgent: NFR-004 fixes its visibility at one second, so it
is never held for quiet hours. Account-security notices also arrive immediately
(architecture.md); every other notification respects the owner's stored zone.

A delivery record carries pseudonymous identifiers and a fixed reason code; the
recipient address, display name, title, and body never enter a record or a log
line (``services/api/AGENTS.md`` observability allowlist).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from app.notifications.clients import (
    EmailMessage,
    PushClient,
    PushMessage,
    TransactionalEmailClient,
)
from app.notifications.config import NotificationSettings
from app.notifications.models import NotificationPreference
from app.notifications.quiet_hours import is_quiet_hours
from app.persistence.models.enums import NotificationChannel

logger = logging.getLogger("app.notifications")


class NotificationKind(StrEnum):
    """Why a notification is sent. The kind selects copy and quiet-hours policy."""

    APPROVAL_PROMPT = "approval_prompt"
    SECURITY_NOTICE = "security_notice"
    ACTION_FAILED = "action_failed"
    ACTION_AUTHENTICATION = "action_authentication"
    FRIEND_REQUEST = "friend_request"
    INVITE = "invite"
    DIGEST = "digest"


# NFR-004 and architecture.md: the approval prompt, account-security notices,
# and a payment-authentication prompt are delivered immediately, whatever the
# owner's quiet window says.
_QUIET_HOURS_BYPASS = frozenset(
    {
        NotificationKind.APPROVAL_PROMPT,
        NotificationKind.SECURITY_NOTICE,
        NotificationKind.ACTION_AUTHENTICATION,
    }
)


class DeliveryChannel(StrEnum):
    """A single transport. ``both`` is a preference, never a channel."""

    PUSH = "push"
    EMAIL = "email"


class DeliveryStatus(StrEnum):
    """The outcome of one delivery attempt or the reason none was attempted."""

    QUEUED = "queued"
    SENT = "sent"
    FAILED = "failed"
    HELD = "held"
    SUPPRESSED = "suppressed"


class DeliveryReason(StrEnum):
    """Fixed reason codes; a provider message never reaches a record."""

    QUIET_HOURS = "quiet_hours"
    CHANNELS_OFF = "channels_off"
    CLIENT_UNAVAILABLE = "client_unavailable"
    NO_DESTINATION = "no_destination"
    DELIVERY_FAILED = "delivery_failed"
    TIMEOUT = "timeout"


@dataclass(frozen=True, slots=True)
class Notification:
    """One notification the service wants delivered.

    ``email_to`` is present when the notification has an email variant; the push
    variant always addresses the owner and is resolved by the push client.
    """

    kind: NotificationKind
    user_id: str
    title: str
    body: str
    data: dict[str, str] = field(default_factory=dict)
    email_to: str | None = None
    urgent: bool = False


@dataclass(frozen=True, slots=True)
class DeliveryRecord:
    """The receipt for one attempt, or the reason no attempt was made."""

    id: str
    notification: NotificationKind
    user_id: str
    channel: DeliveryChannel | None
    status: DeliveryStatus
    attempted_at: datetime
    provider_message_id: str | None = None
    reason: DeliveryReason | None = None


class NotificationDispatcher:
    """Apply owner preference and deliver over the configured boundaries."""

    def __init__(
        self,
        *,
        settings: NotificationSettings,
        push: PushClient | None = None,
        email: TransactionalEmailClient | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._settings = settings
        self._push = push
        self._email = email
        self._clock = clock or (lambda: datetime.now(UTC))

    async def dispatch(
        self,
        notification: Notification,
        *,
        preference: NotificationPreference,
        time_zone: str,
    ) -> list[DeliveryRecord]:
        """Deliver according to the owner's preference and quiet window.

        ``time_zone`` is the owner's stored ``User.timeZone``. The dispatcher
        converts its injected server clock into that zone, so the instant is
        never supplied or interpreted by the caller.
        """
        channels = self._channels(preference.channels)
        if not channels:
            return [
                self._record(
                    notification,
                    channel=None,
                    status=DeliveryStatus.SUPPRESSED,
                    reason=DeliveryReason.CHANNELS_OFF,
                )
            ]

        if (
            not notification.urgent
            and notification.kind not in _QUIET_HOURS_BYPASS
            and is_quiet_hours(
                quiet_start=preference.quiet_start,
                quiet_end=preference.quiet_end,
                time_zone=time_zone,
                now=self._clock(),
            )
        ):
            return [
                self._record(
                    notification,
                    channel=channel,
                    status=DeliveryStatus.HELD,
                    reason=DeliveryReason.QUIET_HOURS,
                )
                for channel in channels
            ]

        if channels == [DeliveryChannel.PUSH, DeliveryChannel.EMAIL]:
            push_record = await self._deliver_push(notification)
            if push_record.status == DeliveryStatus.SENT:
                return [push_record]
            return [push_record, await self._deliver_email(notification)]
        if channels == [DeliveryChannel.PUSH]:
            return [await self._deliver_push(notification)]
        return [await self._deliver_email(notification)]

    async def deliver_email(self, notification: Notification) -> DeliveryRecord:
        """Send one transactional email now, outside owner preference and quiet hours.

        This is the path an invite uses: the recipient is not the owner, and the
        owner chose to send the invitation at that moment.
        """
        return await self._deliver_email(notification)

    @staticmethod
    def _channels(preference: NotificationChannel) -> list[DeliveryChannel]:
        if preference is NotificationChannel.PUSH:
            return [DeliveryChannel.PUSH]
        if preference is NotificationChannel.EMAIL:
            return [DeliveryChannel.EMAIL]
        if preference is NotificationChannel.BOTH:
            # ``both`` allows email as the fallback, not a duplicate on success.
            return [DeliveryChannel.PUSH, DeliveryChannel.EMAIL]
        return []

    async def _deliver_push(self, notification: Notification) -> DeliveryRecord:
        if self._push is None:
            return self._record(
                notification,
                channel=DeliveryChannel.PUSH,
                status=DeliveryStatus.FAILED,
                reason=DeliveryReason.CLIENT_UNAVAILABLE,
            )
        message = PushMessage(
            user_id=notification.user_id,
            title=notification.title,
            body=notification.body,
            data=dict(notification.data),
        )
        return await self._attempt(
            notification,
            channel=DeliveryChannel.PUSH,
            timeout_seconds=self._settings.push_timeout_seconds,
            call=self._push.send,
            message=message,
        )

    async def _deliver_email(self, notification: Notification) -> DeliveryRecord:
        if self._email is None:
            return self._record(
                notification,
                channel=DeliveryChannel.EMAIL,
                status=DeliveryStatus.FAILED,
                reason=DeliveryReason.CLIENT_UNAVAILABLE,
            )
        if not notification.email_to:
            return self._record(
                notification,
                channel=DeliveryChannel.EMAIL,
                status=DeliveryStatus.FAILED,
                reason=DeliveryReason.NO_DESTINATION,
            )
        message = EmailMessage(
            to=notification.email_to,
            subject=notification.title,
            text=notification.body,
        )
        return await self._attempt(
            notification,
            channel=DeliveryChannel.EMAIL,
            timeout_seconds=self._settings.email_timeout_seconds,
            call=self._email.send,
            message=message,
        )

    async def _attempt(
        self,
        notification: Notification,
        *,
        channel: DeliveryChannel,
        timeout_seconds: float,
        call: Callable[[Any], Awaitable[str | None]],
        message: EmailMessage | PushMessage,
    ) -> DeliveryRecord:
        try:
            async with asyncio.timeout(timeout_seconds):
                provider_message_id = await call(message)
        except TimeoutError:
            return self._record(
                notification,
                channel=channel,
                status=DeliveryStatus.FAILED,
                reason=DeliveryReason.TIMEOUT,
            )
        except Exception as exc:
            logger.warning(
                "notification delivery failed",
                extra={
                    "notificationKind": notification.kind.value,
                    "channel": channel.value,
                    "errorType": type(exc).__name__,
                },
            )
            return self._record(
                notification,
                channel=channel,
                status=DeliveryStatus.FAILED,
                reason=DeliveryReason.DELIVERY_FAILED,
            )
        return self._record(
            notification,
            channel=channel,
            status=DeliveryStatus.SENT,
            provider_message_id=provider_message_id,
        )

    def _record(
        self,
        notification: Notification,
        *,
        channel: DeliveryChannel | None,
        status: DeliveryStatus,
        reason: DeliveryReason | None = None,
        provider_message_id: str | None = None,
    ) -> DeliveryRecord:
        return DeliveryRecord(
            id=str(uuid4()),
            notification=notification.kind,
            user_id=notification.user_id,
            channel=channel,
            status=status,
            attempted_at=self._clock(),
            provider_message_id=provider_message_id,
            reason=reason,
        )


__all__ = [
    "DeliveryChannel",
    "DeliveryReason",
    "DeliveryRecord",
    "DeliveryStatus",
    "Notification",
    "NotificationDispatcher",
    "NotificationKind",
]
