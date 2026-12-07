"""Owner notices an action raises (FEAT-006, FEAT-007, NFR-004).

The action module asks this port and never touches a delivery transport. The
notifications module implements it over the worker's delivery queue, so copy,
channel preference, and quiet hours stay in the notification module and the
worker. A call carries entity identifiers only; an action description, a
recipient, and an approval note never enter a delivery payload
(services/api/AGENTS.md observability allowlist).

A notice is best-effort: the action, approval, or execution row is already
committed when the port is called, and the implementation records a failed
enqueue without failing the product action (FEAT-007 edge case: an approval
notification that fails leaves the request visible in the action log and thread).
"""

from __future__ import annotations

from typing import Protocol


class ActionNotifier(Protocol):
    """The owner notices the action lifecycle raises."""

    async def approval_requested(
        self, *, owner_user_id: str, action_id: str, approval_id: str
    ) -> None:
        """Tell the owner an action is waiting for a decision (FEAT-007, NFR-004)."""
        ...

    async def execution_failed(
        self, *, owner_user_id: str, action_id: str
    ) -> None:
        """Tell the owner an external action failed (FEAT-006)."""
        ...

    async def authentication_required(
        self, *, owner_user_id: str, action_id: str
    ) -> None:
        """Tell the owner a purchase needs the Stripe authentication step (FEAT-006)."""
        ...


__all__ = ["ActionNotifier"]