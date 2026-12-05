"""The one read the conversation list needs from the actions module (C-001).

``ThreadListItem.waitingForOwner`` reports whether a thread has an Approval that is
still pending and before its expiry. Approvals are owned by the actions module, so
this module never queries the ``approvals`` or ``actions`` tables: it asks the
port below, which the conversation dependencies wire to the actions reader.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol


class PendingApprovalReader(Protocol):
    """The actions module's answer for which threads are waiting on the owner."""

    async def pending_thread_ids(
        self, thread_ids: Sequence[str], *, now: datetime
    ) -> set[str]:
        """Return the subset of ``thread_ids`` with a live pending Approval."""
        ...


class NoPendingApprovals:
    """Empty reader for a service built without the actions module's port."""

    async def pending_thread_ids(
        self, thread_ids: Sequence[str], *, now: datetime
    ) -> set[str]:
        return set()


__all__ = ["NoPendingApprovals", "PendingApprovalReader"]
