"""Notification preference and invite-email rules (C-001; FEAT-003, Screen 11, Screen 18).

The service owns one transaction per preference write and delegates every
delivery to the dispatcher. An invite is the one notification this process
sends: the recipient is not the owner, so owner channels and quiet hours do not
apply, and the email carries the single-use link the inviter created. When a
notification job queue is configured, the invite is published for the
notification worker and delivered by it; the direct dispatcher remains the
fallback when the queue is unavailable.

Digest building is FEAT-012 and is absent by design; ``digestHour`` is read and
saved here only so the digest worker can consume it.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime
from urllib.parse import quote
from uuid import uuid4

from app.errors import ProblemException
from app.notifications import repository
from app.notifications.config import NotificationSettings
from app.notifications.dispatch import (
    DeliveryChannel,
    DeliveryRecord,
    DeliveryStatus,
    Notification,
    NotificationDispatcher,
    NotificationKind,
)
from app.notifications.jobs import NotificationJob, NotificationJobQueue
from app.notifications.schemas import (
    NotificationPreferenceModel,
    PutNotificationPreferenceRequest,
)
from app.persistence.database import Database
from app.telemetry.jobs import JobQueueUnavailable

logger = logging.getLogger("app.notifications")

_INVITE_SUBJECT = "You're invited to Umbra"


def _invite_body(*, inviter_display_name: str, link: str) -> str:
    """Compose the plain-text invite; the link is the only actionable content."""
    return (
        "Hello,\n\n"
        f"{inviter_display_name} would like to connect with you on Umbra. "
        "Open this link to see the invitation and choose whether your shadows "
        "may speak:\n\n"
        f"{link}\n\n"
        "The link works once and expires in seven days. If you were not expecting "
        "this invitation, you can ignore this email.\n\n"
        "— Umbra"
    )


def _invite_notification_id(invite_token: str) -> str:
    """Return the stable effect key for one invitation.

    Hashing keeps the single-use token out of the job id while remaining stable
    across a replay: the token never changes for an invitation.
    """
    digest = hashlib.sha256(invite_token.encode("utf-8")).hexdigest()[:48]
    return f"invite:{digest}"


class NotificationService:
    """Read and replace preferences, and send the invitation email."""

    def __init__(
        self,
        *,
        database: Database,
        dispatcher: NotificationDispatcher,
        settings: NotificationSettings,
        jobs: NotificationJobQueue | None = None,
    ) -> None:
        self._database = database
        self._dispatcher = dispatcher
        self._settings = settings
        self._jobs = jobs

    async def get_preference(self, *, user_id: str) -> NotificationPreferenceModel:
        """Return the owner's preference, or report that none is saved yet."""
        async with self._database.session() as session:
            preference = await repository.get_preference(session, user_id=user_id)
        if preference is None:
            raise ProblemException(
                status=404,
                detail="No notification preference has been saved yet.",
            )
        return NotificationPreferenceModel.model_validate(preference)

    async def put_preference(
        self, *, user_id: str, payload: PutNotificationPreferenceRequest
    ) -> NotificationPreferenceModel:
        """Create the owner's preference or replace it wholesale."""
        async with self._database.unit_of_work() as uow:
            preference = await repository.get_preference(uow.session, user_id=user_id)
            if preference is None:
                preference = await repository.add_preference(
                    uow.session,
                    user_id=user_id,
                    digest_hour=payload.digest_hour,
                    channels=payload.channels,
                    quiet_start=payload.quiet_start,
                    quiet_end=payload.quiet_end,
                )
            else:
                preference.digest_hour = payload.digest_hour
                preference.channels = payload.channels
                preference.quiet_start = payload.quiet_start
                preference.quiet_end = payload.quiet_end
            result = NotificationPreferenceModel.model_validate(preference)
        return result

    async def send_invite_email(
        self,
        *,
        inviter_id: str,
        inviter_display_name: str,
        invitee_email: str,
        invite_token: str,
    ) -> DeliveryRecord:
        """Deliver the single-use invite link to the person the owner named.

        The notification worker delivers it when the job queue is configured;
        otherwise the direct dispatcher sends it. A queue or provider failure is
        returned as a record, never raised: the invite row already exists and the
        owner still has the shareable link (FEAT-003).
        """
        link = self._settings.invite_link_template.format(
            token=quote(invite_token, safe="")
        )
        if self._jobs is not None:
            queued = await self._enqueue_invite(
                inviter_id=inviter_id,
                inviter_display_name=inviter_display_name,
                invitee_email=invitee_email,
                invite_token=invite_token,
                link=link,
            )
            if queued is not None:
                return queued

        notification = Notification(
            kind=NotificationKind.INVITE,
            user_id=inviter_id,
            title=_INVITE_SUBJECT,
            body=_invite_body(inviter_display_name=inviter_display_name, link=link),
            email_to=invitee_email,
        )
        return await self._dispatcher.deliver_email(notification)

    async def _enqueue_invite(
        self,
        *,
        inviter_id: str,
        inviter_display_name: str,
        invitee_email: str,
        invite_token: str,
        link: str,
    ) -> DeliveryRecord | None:
        """Publish the invite, or return ``None`` so the caller can send directly."""
        jobs = self._jobs
        if jobs is None:
            return None
        notification_id = _invite_notification_id(invite_token)
        job = NotificationJob(
            notification_id=notification_id,
            kind=NotificationKind.INVITE,
            user_id=inviter_id,
            email_to=invitee_email,
            variables={
                "inviter": inviter_display_name,
                "link": link,
            },
        )
        try:
            await jobs.enqueue(job)
        except JobQueueUnavailable:
            # The invite row is committed; fall back to the direct transport so
            # a queue outage does not also lose the invitation email.
            logger.warning(
                "invite job was not queued; sending directly",
                extra={"notificationKind": NotificationKind.INVITE.value},
            )
            return None
        return DeliveryRecord(
            id=str(uuid4()),
            notification=NotificationKind.INVITE,
            user_id=inviter_id,
            channel=DeliveryChannel.EMAIL,
            status=DeliveryStatus.QUEUED,
            attempted_at=datetime.now(UTC),
        )


__all__ = ["NotificationService"]
