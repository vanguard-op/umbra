"""Analytics events for actions and approvals (EVT-014 to EVT-020; FEAT-006 to FEAT-008).

The taxonomy fixes each payload. ``action_proposed`` carries ``category``,
``riskLevel``, and ``costCents``; ``action_approved`` and ``action_denied`` carry
``category`` and ``riskLevel``; ``action_executed`` carries ``category``,
``targetService``, and ``costCents``; ``action_failed`` and ``action_undone``
carry ``category`` and ``status``; ``connection_linked`` carries ``provider``.

Events are emitted after the unit of work commits, so a failed write never
reports an event. No action description, recipient, approval note, provider
reference, or display name enters a payload (services/api/AGENTS.md).
"""

from __future__ import annotations

import logging
from typing import Any

from app.actions.models import Action
from app.actions.schemas import ActionModel
from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.actions.analytics")

EVT_ACTION_PROPOSED = "EVT-014"
EVT_ACTION_APPROVED = "EVT-015"
EVT_ACTION_DENIED = "EVT-016"
EVT_ACTION_EXECUTED = "EVT-017"
EVT_ACTION_FAILED = "EVT-018"
EVT_ACTION_UNDONE = "EVT-019"
EVT_CONNECTION_LINKED = "EVT-020"

ActionRow = Action | ActionModel


def _field(row: ActionRow, snake: str, camel: str) -> Any:
    """Read a property from the ORM row or its camelCase response model."""
    value = getattr(row, snake, None)
    return getattr(row, camel) if value is None else value


class ActionAnalytics:
    """Emit the action and connection events with the declared properties."""

    def _emit(self, event: str, event_id: str, properties: dict[str, Any]) -> None:
        payload: dict[str, object] = {
            "event": event,
            "eventId": event_id,
            "correlationId": current_correlation_id(),
            **properties,
        }
        logger.info("analytics event", extra=payload)

    def action_proposed(self, action: ActionRow) -> None:
        """EVT-014: a shadow proposes an action, whether or not it needs approval."""
        self._emit(
            "action_proposed",
            EVT_ACTION_PROPOSED,
            {
                "category": action.category.value,
                "riskLevel": _field(action, "risk_level", "riskLevel").value,
                "costCents": _field(action, "cost_cents", "costCents"),
            },
        )

    def action_approved(self, action: ActionRow) -> None:
        """EVT-015: an owner approves a proposed action."""
        self._emit(
            "action_approved",
            EVT_ACTION_APPROVED,
            {
                "category": action.category.value,
                "riskLevel": _field(action, "risk_level", "riskLevel").value,
            },
        )

    def action_denied(self, action: ActionRow) -> None:
        """EVT-016: an owner denies a proposed action."""
        self._emit(
            "action_denied",
            EVT_ACTION_DENIED,
            {
                "category": action.category.value,
                "riskLevel": _field(action, "risk_level", "riskLevel").value,
            },
        )

    def action_executed(self, action: ActionRow) -> None:
        """EVT-017: an external action completes."""
        self._emit(
            "action_executed",
            EVT_ACTION_EXECUTED,
            {
                "category": action.category.value,
                "targetService": _field(
                    action, "target_service", "targetService"
                ).value,
                "costCents": _field(action, "cost_cents", "costCents"),
            },
        )

    def action_failed(self, action: ActionRow) -> None:
        """EVT-018: an external action fails after its retries."""
        self._emit(
            "action_failed",
            EVT_ACTION_FAILED,
            {
                "category": action.category.value,
                "status": action.status.value,
            },
        )

    def action_undone(self, action: ActionRow) -> None:
        """EVT-019: an executed action is reversed."""
        self._emit(
            "action_undone",
            EVT_ACTION_UNDONE,
            {
                "category": action.category.value,
                "status": action.status.value,
            },
        )

    def connection_linked(self, provider: str) -> None:
        """EVT-020: a provider grant is stored by the connector."""
        self._emit(
            "connection_linked",
            EVT_CONNECTION_LINKED,
            {"provider": provider},
        )


__all__ = [
    "EVT_ACTION_APPROVED",
    "EVT_ACTION_DENIED",
    "EVT_ACTION_EXECUTED",
    "EVT_ACTION_FAILED",
    "EVT_ACTION_PROPOSED",
    "EVT_ACTION_UNDONE",
    "EVT_CONNECTION_LINKED",
    "ActionAnalytics",
]