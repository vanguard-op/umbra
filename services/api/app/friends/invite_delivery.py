"""Invite email delivery through the notification service (C-001; FEAT-003, Screen 11).

An invitation addressed to an email sends its single-use link through the
notification service's transactional email boundary. Delivery is a side effect of
a committed invite: a provider failure is recorded and never rolls the invite back,
so the owner still has the shareable link (FEAT-003).
"""

from __future__ import annotations

import logging
from typing import Protocol

from app.notifications.dispatch import DeliveryStatus
from app.notifications.service import NotificationService

logger = logging.getLogger("app.friends.invites")


class InviteDelivery(Protocol):
    """The invite email boundary the friend graph needs, owned by notifications."""

    async def send(
        self,
        *,
        inviter_id: str,
        inviter_display_name: str,
        invitee_email: str,
        invite_token: str,
    ) -> None: ...


class NotificationInviteDelivery:
    """Send the invite link through the notification service."""

    def __init__(self, notifications: NotificationService) -> None:
        self._notifications = notifications

    async def send(
        self,
        *,
        inviter_id: str,
        inviter_display_name: str,
        invitee_email: str,
        invite_token: str,
    ) -> None:
        """Deliver one invite email and record a failed attempt without raising."""
        record = await self._notifications.send_invite_email(
            inviter_id=inviter_id,
            inviter_display_name=inviter_display_name,
            invitee_email=invitee_email,
            invite_token=invite_token,
        )
        if record.status not in {DeliveryStatus.SENT, DeliveryStatus.QUEUED}:
            # The receipt is the failure record; the invite row stays valid.
            logger.warning(
                "invite email was not delivered",
                extra={
                    "notificationKind": record.notification.value,
                    "channel": None if record.channel is None else record.channel.value,
                    "deliveryStatus": record.status.value,
                    "reason": None if record.reason is None else record.reason.value,
                },
            )


__all__ = ["InviteDelivery", "NotificationInviteDelivery"]
