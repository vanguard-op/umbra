"""Queue the owner notices an action lifecycle raises (FEAT-006, FEAT-007, NFR-004).

The adapter turns an :class:`app.actions.notifications.ActionNotifier` call into
one notification delivery job for the worker. The approval prompt is urgent, so
NFR-004's one-second visibility budget is not spent on the owner's quiet window;
the purchase-authentication prompt is urgent for the same reason, because the
Stripe step expires while the owner waits. An execution failure is an ordinary
notice and respects the owner's stored quiet hours.

Every job's ``notificationId`` is derived from the entity it names, so a
redelivery of the same approval, failure, or challenge produces no second push.
A payload carries entity identifiers only; copy is resolved by the worker from
its template by kind.
"""

from __future__ import annotations

import logging

from app.notifications.dispatch import NotificationKind
from app.notifications.jobs import NotificationJob, NotificationJobQueue

logger = logging.getLogger("app.notifications.actions")


class QueuedActionNotifier:
    """Publish action notices on the notification worker's topic."""

    def __init__(self, jobs: NotificationJobQueue) -> None:
        self._jobs = jobs

    async def approval_requested(
        self, *, owner_user_id: str, action_id: str, approval_id: str
    ) -> None:
        """EVT-015's surface: an action waits for the owner's decision (FEAT-007)."""
        await self._send(
            notification_id=f"approval:{approval_id}",
            kind=NotificationKind.APPROVAL_PROMPT,
            owner_user_id=owner_user_id,
            action_id=action_id,
            data={"actionId": action_id, "approvalId": approval_id},
            urgent=True,
        )

    async def execution_failed(
        self, *, owner_user_id: str, action_id: str
    ) -> None:
        """An external action failed after its retries (FEAT-006)."""
        await self._send(
            notification_id=f"action-failed:{action_id}",
            kind=NotificationKind.ACTION_FAILED,
            owner_user_id=owner_user_id,
            action_id=action_id,
            data={"actionId": action_id},
        )

    async def authentication_required(
        self, *, owner_user_id: str, action_id: str
    ) -> None:
        """A challenged purchase waits on the Stripe-hosted step (FEAT-006, NFR-040)."""
        await self._send(
            notification_id=f"action-authentication:{action_id}",
            kind=NotificationKind.ACTION_AUTHENTICATION,
            owner_user_id=owner_user_id,
            action_id=action_id,
            data={"actionId": action_id},
            urgent=True,
        )

    async def _send(
        self,
        *,
        notification_id: str,
        kind: NotificationKind,
        owner_user_id: str,
        action_id: str,
        data: dict[str, str],
        urgent: bool = False,
    ) -> None:
        """Publish one notice, recording a queue failure without failing the action."""
        job = NotificationJob(
            notification_id=notification_id,
            kind=kind,
            user_id=owner_user_id,
            data=data,
            urgent=urgent,
        )
        try:
            await self._jobs.enqueue(job)
        except Exception as exc:
            # The approval, failure, or challenge row is already committed; the
            # owner can still see it in the action log and thread (FEAT-007).
            logger.warning(
                "action notification was not queued",
                extra={
                    "notificationKind": kind.value,
                    "actionId": action_id,
                    "errorType": type(exc).__name__,
                },
            )


__all__ = ["QueuedActionNotifier"]