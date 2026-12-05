"""Analytics events for conversations (``docs/Umbra/analytics.md``).

The API emits the product events through the structured logger, the same path the
friend graph uses. Payloads carry only the pseudonymous identifier and the one
property the taxonomy declares for each event, ``kind``; thread content, message
bodies, and display names never enter an event.
"""

from __future__ import annotations

import logging

from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.conversations.analytics")

EVT_THREAD_OPENED = "EVT-009"
EVT_SHADOW_MESSAGE_SENT = "EVT-010"
EVT_THREAD_RESOLVED = "EVT-011"
EVT_TAKEOVER_STARTED = "EVT-012"


class ConversationAnalytics:
    """Emit the FEAT-004 events with their declared key property."""

    def _emit(self, event: str, event_id: str, user_id: str, *, kind: str) -> None:
        logger.info(
            "analytics event",
            extra={
                "event": event,
                "eventId": event_id,
                "userId": user_id,
                "correlationId": current_correlation_id(),
                "kind": kind,
            },
        )

    def thread_opened(self, *, user_id: str, kind: str) -> None:
        """EVT-009: a thread becomes readable by an owner."""
        self._emit("thread_opened", EVT_THREAD_OPENED, user_id, kind=kind)

    def shadow_message_sent(self, *, user_id: str, kind: str) -> None:
        """EVT-010: a shadow message is delivered."""
        self._emit("shadow_message_sent", EVT_SHADOW_MESSAGE_SENT, user_id, kind=kind)

    def thread_resolved(self, *, user_id: str, kind: str) -> None:
        """EVT-011: a thread ends with a confirmed outcome."""
        self._emit("thread_resolved", EVT_THREAD_RESOLVED, user_id, kind=kind)

    def takeover_started(self, *, user_id: str, kind: str) -> None:
        """EVT-012: an owner takes over a shadow thread."""
        self._emit("takeover_started", EVT_TAKEOVER_STARTED, user_id, kind=kind)
