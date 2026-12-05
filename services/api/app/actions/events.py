"""Analytics events for actions and approvals (EVT-014 to EVT-016; FEAT-007).

The taxonomy fixes the payload: ``action_proposed`` carries ``category``,
``riskLevel``, and ``costCents``; ``action_approved`` and ``action_denied`` carry
``category`` and ``riskLevel``. Events are emitted after the unit of work commits,
and no action description, recipient, approval note, or display name enters a
payload.
"""

from __future__ import annotations

import logging

from app.actions.models import Action
from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.actions.analytics")

EVT_ACTION_PROPOSED = "EVT-014"
EVT_ACTION_APPROVED = "EVT-015"
EVT_ACTION_DENIED = "EVT-016"


class ActionAnalytics:
    """Emit the FEAT-007 events with the properties the taxonomy declares."""

    def _emit(
        self,
        event: str,
        event_id: str,
        action: Action,
        *,
        include_cost: bool = False,
    ) -> None:
        payload: dict[str, object] = {
            "event": event,
            "eventId": event_id,
            "correlationId": current_correlation_id(),
            "category": action.category.value,
            "riskLevel": action.risk_level.value,
        }
        if include_cost:
            payload["costCents"] = action.cost_cents
        logger.info("analytics event", extra=payload)

    def action_proposed(self, action: Action) -> None:
        """EVT-014: a shadow proposes an action, whether or not it needs approval."""
        self._emit("action_proposed", EVT_ACTION_PROPOSED, action, include_cost=True)

    def action_approved(self, action: Action) -> None:
        """EVT-015: an owner approves a proposed action."""
        self._emit("action_approved", EVT_ACTION_APPROVED, action)

    def action_denied(self, action: Action) -> None:
        """EVT-016: an owner denies a proposed action."""
        self._emit("action_denied", EVT_ACTION_DENIED, action)


__all__ = [
    "EVT_ACTION_APPROVED",
    "EVT_ACTION_DENIED",
    "EVT_ACTION_PROPOSED",
    "ActionAnalytics",
]
