"""Notification preference, digest read, and invite-email rules (C-001).

Covers FEAT-003, FEAT-012, and Screens 11, 18, and 27.

The service owns one transaction per preference write and delegates every
delivery to the dispatcher. An invite is the one notification this process
sends: the recipient is not the owner, so owner channels and quiet hours do not
apply, and the email carries the single-use link the inviter created. When a
notification job queue is configured, the invite is published for the
notification worker and delivered by it; the direct dispatcher remains the
fallback when the queue is unavailable.

The digest read is owner-scoped and assembled from the persisted Digest and
DigestItem rows: every item names its target by identifier, so the text,
participant, and result are read live from that thread or action. A retry accepts
only when the caller's latest digest failed and publishes one rebuild job; it
never builds the digest in this process (FEAT-012, Screen 27).
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Sequence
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
from app.notifications.jobs import (
    DigestRebuildJob,
    DigestRebuildQueue,
    NotificationJob,
    NotificationJobQueue,
)
from app.notifications.models import Digest, DigestItem
from app.notifications.pagination import decode_cursor, encode_cursor
from app.notifications.schemas import (
    DigestCountsModel,
    DigestItemModel,
    DigestModel,
    DigestPage,
    NotificationPreferenceModel,
    PutNotificationPreferenceRequest,
)
from app.persistence.database import Database
from app.persistence.models.enums import DigestItemCategory, DigestState
from app.telemetry.jobs import JobQueueUnavailable

logger = logging.getLogger("app.notifications")

_INVITE_SUBJECT = "You're invited to Umbra"

# FEAT-012 orders pending approvals first, oldest first, then resolved threads,
# executed actions, and unfinished work, newest first within each category.
_DIGEST_CATEGORY_ORDER: tuple[DigestItemCategory, ...] = (
    DigestItemCategory.PENDING_APPROVAL,
    DigestItemCategory.RESOLVED_THREAD,
    DigestItemCategory.EXECUTED_ACTION,
    DigestItemCategory.UNFINISHED,
)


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


def _as_utc(value: datetime) -> datetime:
    """Return a declared UTC instant even when the driver drops its offset."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _cursor_or_bad_request(cursor: str | None) -> None:
    """Reject a cursor this module did not issue with the contract's 400."""
    if cursor is None:
        return
    try:
        decode_cursor(cursor)
    except ValueError as exc:
        raise ProblemException(status=400, detail="The cursor is not valid.") from exc


def _ordered_digest_items(items: Sequence[DigestItem]) -> list[DigestItem]:
    """Return the items in the digest's declared display order."""
    grouped: dict[DigestItemCategory, list[DigestItem]] = {
        category: [] for category in _DIGEST_CATEGORY_ORDER
    }
    for item in items:
        grouped[item.category].append(item)
    ordered: list[DigestItem] = []
    for category in _DIGEST_CATEGORY_ORDER:
        rows = grouped[category]
        rows.sort(
            key=lambda item: (item.occurred_at, item.id),
            reverse=category is not DigestItemCategory.PENDING_APPROVAL,
        )
        ordered.extend(rows)
    return ordered


def _digest_model(digest: Digest, items: Sequence[DigestItem]) -> DigestModel:
    """Project one digest and its items into the transport view."""
    ordered = _ordered_digest_items(items)
    counts = {category: 0 for category in _DIGEST_CATEGORY_ORDER}
    for item in ordered:
        counts[item.category] += 1
    return DigestModel(
        id=digest.id,
        user_id=digest.user_id,
        period_start=_as_utc(digest.period_start),
        period_end=_as_utc(digest.period_end),
        generated_at=_as_utc(digest.generated_at),
        state=digest.state,
        delivered_at=(
            _as_utc(digest.delivered_at) if digest.delivered_at is not None else None
        ),
        items=[
            DigestItemModel(
                id=item.id,
                digest_id=item.digest_id,
                category=item.category,
                target_type=item.target_type,
                target_id=item.target_id,
                occurred_at=_as_utc(item.occurred_at),
            )
            for item in ordered
        ],
        counts=DigestCountsModel(
            resolved_thread=counts[DigestItemCategory.RESOLVED_THREAD],
            executed_action=counts[DigestItemCategory.EXECUTED_ACTION],
            pending_approval=counts[DigestItemCategory.PENDING_APPROVAL],
            unfinished=counts[DigestItemCategory.UNFINISHED],
        ),
    )


def _next_cursor(rows: Sequence[Digest], limit: int, all_rows: Sequence[Digest]) -> str | None:
    """Return the cursor for the next page, or None on the last page."""
    if len(all_rows) <= limit or not rows:
        return None
    return encode_cursor(rows[-1].period_end, rows[-1].id)


class NotificationService:
    """Read and replace preferences, read digests, and send the invitation email."""

    def __init__(
        self,
        *,
        database: Database,
        dispatcher: NotificationDispatcher,
        settings: NotificationSettings,
        jobs: NotificationJobQueue | None = None,
        digest_jobs: DigestRebuildQueue | None = None,
    ) -> None:
        self._database = database
        self._dispatcher = dispatcher
        self._settings = settings
        self._jobs = jobs
        self._digest_jobs = digest_jobs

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

    async def list_digests(
        self,
        *,
        owner_user_id: str,
        cursor: str | None,
        limit: int,
    ) -> DigestPage:
        """Return the owner's digest history, newest period first."""
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            rows = await repository.list_digests(
                uow.session,
                owner_user_id=owner_user_id,
                cursor=cursor,
                limit=limit,
            )
            page_rows = rows[:limit]
            next_cursor = _next_cursor(page_rows, limit, rows)
            items = await repository.list_items(
                uow.session, digest_ids=[digest.id for digest in page_rows]
            )
        items_by_digest: dict[str, list[DigestItem]] = {
            digest.id: [] for digest in page_rows
        }
        for item in items:
            items_by_digest[item.digest_id].append(item)
        return DigestPage(
            items=[
                _digest_model(digest, items_by_digest[digest.id])
                for digest in page_rows
            ],
            next_cursor=next_cursor,
        )

    async def get_digest(
        self, *, owner_user_id: str, digest_id: str
    ) -> DigestModel:
        """Read one owned digest with its items, or answer 404."""
        async with self._database.unit_of_work() as uow:
            digest = await repository.get_digest(
                uow.session, owner_user_id=owner_user_id, digest_id=digest_id
            )
            if digest is None:
                raise ProblemException(status=404, detail="The digest was not found.")
            items = await repository.list_items(uow.session, digest_ids=[digest.id])
        return _digest_model(digest, items)

    async def retry_digest(self, *, owner_user_id: str) -> None:
        """Accept a rebuild of the owner's latest digest when it failed."""
        async with self._database.unit_of_work() as uow:
            latest = await repository.latest_digest(
                uow.session, owner_user_id=owner_user_id
            )
            if latest is None or latest.state is not DigestState.FAILED:
                raise ProblemException(
                    status=409,
                    detail="The latest digest has not failed.",
                )
            job = DigestRebuildJob(
                digest_id=latest.id,
                user_id=latest.user_id,
                period_start=_as_utc(latest.period_start),
                period_end=_as_utc(latest.period_end),
            )
            try:
                if self._digest_jobs is None:
                    raise JobQueueUnavailable("the digest rebuild queue is unavailable")
                await self._digest_jobs.enqueue(job)
            except JobQueueUnavailable as exc:
                raise ProblemException(
                    status=503,
                    detail="The digest rebuild could not be queued.",
                ) from exc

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
        """Publish the invite, or return None so the caller can send directly."""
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