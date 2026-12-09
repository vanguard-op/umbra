"""Analytics events for the friend graph (``docs/Umbra/analytics.md``).

The API emits the product events through the structured logger, the same path the
Shadow Runtime uses for EVT-029. Payloads carry only the common pseudonymous
identifier and the properties the taxonomy declares; a link token, email, or
display name never enters one.
"""

from __future__ import annotations

import logging

from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.friends.analytics")

EVT_INVITE_SENT = "EVT-005"
EVT_FRIEND_REQUEST_RECEIVED = "EVT-006"
EVT_FRIEND_REQUEST_ACCEPTED = "EVT-007"
EVT_SHADOW_CONSENT_GRANTED = "EVT-008"
EVT_CONSENT_WITHDRAWN = "EVT-022"
EVT_FRIENDSHIP_REVOKED = "EVT-037"
EVT_VOICE_UPDATED = "EVT-038"


class FriendAnalytics:
    """Emit the FEAT-003 events with their declared key properties."""

    def _emit(self, event: str, event_id: str, user_id: str, **properties: object) -> None:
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

    def invite_sent(self, *, user_id: str, status: str) -> None:
        """EVT-005: an invitation link or email is sent."""
        self._emit("invite_sent", EVT_INVITE_SENT, user_id, status=status)

    def friend_request_received(self, *, user_id: str, status: str) -> None:
        """EVT-006: a signed-in recipient opens an invitation."""
        self._emit(
            "friend_request_received",
            EVT_FRIEND_REQUEST_RECEIVED,
            user_id,
            status=status,
        )

    def friend_request_accepted(self, *, user_id: str, shadow_consent: str) -> None:
        """EVT-007: a friendship becomes accepted."""
        self._emit(
            "friend_request_accepted",
            EVT_FRIEND_REQUEST_ACCEPTED,
            user_id,
            shadowConsent=shadow_consent,
        )

    def shadow_consent_granted(self, *, user_id: str, shadow_consent: str) -> None:
        """EVT-008: a recipient grants or changes shadow consent."""
        self._emit(
            "shadow_consent_granted",
            EVT_SHADOW_CONSENT_GRANTED,
            user_id,
            shadowConsent=shadow_consent,
        )

    def consent_withdrawn(self, *, user_id: str, shadow_consent: str) -> None:
        """EVT-022: a recipient withdraws shadow consent (FEAT-010)."""
        self._emit(
            "consent_withdrawn",
            EVT_CONSENT_WITHDRAWN,
            user_id,
            shadowConsent=shadow_consent,
        )

    def friendship_revoked(self, *, user_id: str) -> None:
        """EVT-037: a friendship becomes revoked (FEAT-003, Flow 9)."""
        self._emit("friendship_revoked", EVT_FRIENDSHIP_REVOKED, user_id)

    def voice_updated(self, *, user_id: str, tone: str) -> None:
        """EVT-038: the owner saves the voice their shadow uses for a friend."""
        self._emit(
            "voice_updated",
            EVT_VOICE_UPDATED,
            user_id,
            scope="friendship",
            tone=tone,
        )
