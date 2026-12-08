"""The one read the conversation list needs from the actions module (C-001 rev 13).

``ThreadListItem.pendingDecision`` names the Approval that makes a conversation row
wait on its owner, and ``waitingForOwner`` reports whether that decision exists, so
the two never disagree. Approvals and Actions are owned by the actions module, so
this module never queries their tables: it reads the service below and projects
the summary the row shows (C-001 revision 13, FEAT-007, Screen 7).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol

from app.conversations.schemas import PendingDecision
from app.persistence.models.enums import ActionClass, ApprovalStatus

if TYPE_CHECKING:
    from app.actions.service import ActionService

# The actions service pages an owner's approvals; the list read walks the pages
# it needs to find the earliest-expiring decision per thread.
_PAGE_SIZE = 100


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
    """Project the actions service's pending approvals into the row summary.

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
        wanted = set(thread_ids)
        if not wanted:
            return {}
        moment = _as_utc(now)
        decisions: dict[str, PendingDecision] = {}
        cursor: str | None = None
        while True:
            page = await self._actions.list_approvals(
                owner_user_id=owner_user_id,
                status=ApprovalStatus.PENDING,
                cursor=cursor,
                limit=_PAGE_SIZE,
            )
            for item in page.items:
                thread_id = item.action.threadId
                if thread_id not in wanted:
                    continue
                expires_at = _as_utc(item.approval.expiresAt)
                if expires_at <= moment:
                    continue
                current = decisions.get(thread_id)
                if current is not None and (
                    _as_utc(current.expiresAt),
                    current.approvalId,
                ) <= (expires_at, item.approval.id):
                    continue
                parameters = item.action.parameters or {}
                currency = parameters.get("currency")
                decisions[thread_id] = PendingDecision(
                    approvalId=item.approval.id,
                    actionDescription=item.action.description,
                    actionCategory=item.action.category,
                    costCents=item.action.costCents,
                    currency=(
                        currency
                        if item.action.category == ActionClass.PURCHASE
                        and isinstance(currency, str)
                        else None
                    ),
                    expiresAt=expires_at,
                )
            if page.nextCursor is None:
                return decisions
            cursor = page.nextCursor


__all__ = [
    "ActionPendingDecisions",
    "NoPendingApprovals",
    "PendingApprovalReader",
]
