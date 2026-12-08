"""The one read the conversation list needs from the actions module (C-001 rev 13).

``ThreadListItem.pendingDecision`` names the Approval that makes a conversation row
wait on its owner, and ``waitingForOwner`` reports whether that decision exists, so
the two never disagree. Approvals and Actions are owned by the actions module, so
this module never queries their tables: it asks the service for the summary scoped
to the page's threads and projects it (C-001 revision 13, FEAT-007, Screen 7).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol

from app.conversations.schemas import PendingDecision

if TYPE_CHECKING:
    from app.actions.service import ActionService


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class PendingApprovalReader(Protocol):
    """The actions module's answer for the decisions a thread list shows."""

    async def pending_decisions(
        self,
        thread_ids: Sequence[str],
        *,
        owner_user_id: str,
        now: datetime,
    ) -> dict[str, PendingDecision]:
        """Return each waiting thread's earliest-expiring live pending decision."""
        ...


class NoPendingApprovals:
    """Empty reader for a service built without the actions module's port."""

    async def pending_decisions(
        self,
        thread_ids: Sequence[str],
        *,
        owner_user_id: str,
        now: datetime,
    ) -> dict[str, PendingDecision]:
        return {}


class ActionPendingDecisions:
    """Project the actions service's pending decisions into the row summary.

    Only the fields C-001 revision 13 declares are carried: the approval, the
    action description, category, cost, a purchase's currency, and the expiry. No
    recipient, subject, body, or shared-data description reaches the list read.
    """

    def __init__(self, actions: ActionService) -> None:
        self._actions = actions

    async def pending_decisions(
        self,
        thread_ids: Sequence[str],
        *,
        owner_user_id: str,
        now: datetime,
    ) -> dict[str, PendingDecision]:
        if not thread_ids:
            return {}
        summaries = await self._actions.pending_decisions(
            thread_ids, owner_user_id=owner_user_id, now=_as_utc(now)
        )
        return {
            summary.thread_id: PendingDecision(
                approvalId=summary.approval_id,
                actionDescription=summary.description,
                actionCategory=summary.category,
                costCents=summary.cost_cents,
                currency=summary.currency,
                expiresAt=_as_utc(summary.expires_at),
            )
            for summary in summaries
        }


__all__ = [
    "ActionPendingDecisions",
    "NoPendingApprovals",
    "PendingApprovalReader",
]
