"""Shadow voice analytics (EVT-038, FEAT-013).

A saved shadow voice change emits ``voice_updated`` with only the two properties
the taxonomy declares: the scope ("shadow") and the resulting tone preset. The
formality, reply length, and emoji use values stay out of the payload
(``docs/Umbra/analytics.md``).
"""

from __future__ import annotations

import logging

from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.shadows.analytics")

EVT_VOICE_UPDATED = "EVT-038"


class ShadowAnalytics:
    """Emit the FEAT-013 events with their declared key properties."""

    def voice_updated(self, *, user_id: str, tone: str) -> None:
        """EVT-038: the owner saved a change to the shadow's voice."""
        logger.info(
            "analytics event",
            extra={
                "event": "voice_updated",
                "eventId": EVT_VOICE_UPDATED,
                "userId": user_id,
                "correlationId": current_correlation_id(),
                "scope": "shadow",
                "tone": tone,
            },
        )
