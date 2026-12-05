"""Notification preference and invite-email rules (C-001; FEAT-003, Screen 11, Screen 18).

The service owns one transaction per preference write and delegates every
delivery to the dispatcher. An invite is the one notification this process sends
itself: the recipient is not the owner, so owner channels and quiet hours do not
apply, and the email carries the single-use link the inviter created.

Digest building is FEAT-012 and is absent by design; ``digestHour`` is read and
saved here only so the digest worker can consume it.
"""

from __future__ import annotations

from urllib.parse import quote

from app.errors import ProblemException
from app.notifications import repository
from app.notifications.config import NotificationSettings
from app.notifications.dispatch import (
    DeliveryRecord,
    Notification,
    NotificationDispatcher,
    NotificationKind,
)
from app.notifications.schemas import (
    NotificationPreferenceModel,
    PutNotificationPreferenceRequest,
)
from app.persistence.database import Database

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


class NotificationService:
    """Read and replace preferences, and send the invitation email."""

    def __init__(
        self,
        *,
        database: Database,
        dispatcher: NotificationDispatcher,
        settings: NotificationSettings,
    ) -> None:
        self._database = database
        self._dispatcher = dispatcher
        self._settings = settings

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

        A provider failure is returned as a failed record, never raised: the
        invite row already exists and the owner still has the shareable link
        (FEAT-003).
        """
        link = self._settings.invite_link_template.format(
            token=quote(invite_token, safe="")
        )
        notification = Notification(
            kind=NotificationKind.INVITE,
            user_id=inviter_id,
            title=_INVITE_SUBJECT,
            body=_invite_body(inviter_display_name=inviter_display_name, link=link),
            email_to=invitee_email,
        )
        return await self._dispatcher.deliver_email(notification)


__all__ = ["NotificationService"]
