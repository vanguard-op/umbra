"""Analytics events for conversations (``docs/Umbra/analytics.md``).

The API emits the product events through the structured logger, the same path the
friend graph uses. Payloads carry only the pseudonymous identifier and the
properties the taxonomy declares for each event, ``kind`` or ``cause``; thread
content, message bodies, and display names never enter an event.
"""

from __future__ import annotations

import logging

from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.conversations.analytics")

EVT_THREAD_OPENED = "EVT-009"
EVT_SHADOW_MESSAGE_SENT = "EVT-010"
EVT_THREAD_RESOLVED = "EVT-011"
EVT_TAKEOVER_STARTED = "EVT-012"
EVT_THREAD_PAUSED = "EVT-035"
EVT_THREAD_RESUMED = "EVT-036"
EVT_THREAD_PROPOSAL_SHOWN = "EVT-040"
EVT_THREAD_PROPOSAL_CONFIRMED = "EVT-041"
EVT_THREAD_PROPOSAL_CANCELLED = "EVT-042"
EVT_THREAD_SPAWNED = "EVT-043"


class ConversationAnalytics:
    """Emit the FEAT-004 events with their declared key properties."""

    def _emit(
        self, event: str, event_id: str, user_id: str, properties: dict[str, str]
    ) -> None:
        logger.info(
            "analytics event",
            extra={
                "event": event,
                "eventId": event_id,
                "userId": user_id,
                "correlationId": current_correlation_id(),
                **properties,
            },
        )

    def thread_opened(self, *, user_id: str, kind: str) -> None:
        """EVT-009: a thread becomes readable by an owner."""
        self._emit("thread_opened", EVT_THREAD_OPENED, user_id, {"kind": kind})

    def shadow_message_sent(self, *, user_id: str, kind: str) -> None:
        """EVT-010: a shadow message is delivered."""
        self._emit(
            "shadow_message_sent", EVT_SHADOW_MESSAGE_SENT, user_id, {"kind": kind}
        )

    def thread_resolved(self, *, user_id: str, kind: str) -> None:
        """EVT-011: a thread ends with a confirmed outcome."""
        self._emit("thread_resolved", EVT_THREAD_RESOLVED, user_id, {"kind": kind})

    def takeover_started(self, *, user_id: str, kind: str) -> None:
        """EVT-012: an owner takes over a shadow thread."""
        self._emit("takeover_started", EVT_TAKEOVER_STARTED, user_id, {"kind": kind})

    def thread_paused(self, *, user_id: str, cause: str) -> None:
        """EVT-035: a pause cause is added to a thread."""
        self._emit("thread_paused", EVT_THREAD_PAUSED, user_id, {"cause": cause})

    def thread_resumed(self, *, user_id: str, cause: str) -> None:
        """EVT-036: a pause cause is cleared from a thread."""
        self._emit("thread_resumed", EVT_THREAD_RESUMED, user_id, {"cause": cause})

    def thread_proposal_shown(self, *, user_id: str, status: str) -> None:
        """EVT-040: the owner's shadow conversation renders a proposal."""
        self._emit(
            "thread_proposal_shown",
            EVT_THREAD_PROPOSAL_SHOWN,
            user_id,
            {"status": status},
        )

    def thread_proposal_confirmed(self, *, user_id: str, status: str) -> None:
        """EVT-041: the owner sends a thread proposal."""
        self._emit(
            "thread_proposal_confirmed",
            EVT_THREAD_PROPOSAL_CONFIRMED,
            user_id,
            {"status": status},
        )

    def thread_proposal_cancelled(self, *, user_id: str, status: str) -> None:
        """EVT-042: the owner cancels a thread proposal."""
        self._emit(
            "thread_proposal_cancelled",
            EVT_THREAD_PROPOSAL_CANCELLED,
            user_id,
            {"status": status},
        )

    def thread_spawned(self, *, user_id: str, kind: str) -> None:
        """EVT-043: a confirmed proposal opens a shadow thread."""
        self._emit("thread_spawned", EVT_THREAD_SPAWNED, user_id, {"kind": kind})
