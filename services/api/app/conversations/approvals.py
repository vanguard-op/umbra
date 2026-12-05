"""The one read the conversation list needs from the actions module (C-001).

``ThreadListItem.waitingForOwner`` reports whether a thread has an Approval that is
still pending and before its expiry. Approvals are owned by the actions module, so
this module never queries the ``approvals`` or ``actions`` tables: it asks the
port below. Until the actions module ships its reader, the default answers that no
approval is waiting, which is true for a deployment where no action has been
proposed yet.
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
    """Default reader used until the actions module exposes its query."""

    async def pending_thread_ids(
        self, thread_ids: Sequence[str], *, now: datetime
    ) -> set[str]:
        return set()


__all__ = ["NoPendingApprovals", "PendingApprovalReader"]
