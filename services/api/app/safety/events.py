"""Analytics events for reports and the safety gate (``docs/Umbra/analytics.md``).

EVT-023 carries only the report category. EVT-024 carries the category and the
delivery decision. EVT-025 carries the category of the crisis path the caller
must surface. No event carries report detail, a message body, a display name, or
an email address.
"""

from __future__ import annotations

import logging

from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.safety.analytics")

EVT_REPORT_SUBMITTED = "EVT-023"
EVT_SAFETY_FLAG_RAISED = "EVT-024"
EVT_CRISIS_RESOURCE_SHOWN = "EVT-025"


class SafetyAnalytics:
    """Emit the FEAT-010 and FEAT-011 events with their declared properties."""

    def _emit(
        self,
        event: str,
        event_id: str,
        user_id: str,
        *,
        category: str,
        status: str | None = None,
    ) -> None:
        extra: dict[str, object] = {
            "event": event,
            "eventId": event_id,
            "userId": user_id,
            "correlationId": current_correlation_id(),
            "category": category,
        }
        if status is not None:
            extra["status"] = status
        logger.info("analytics event", extra=extra)

    def report_submitted(self, *, user_id: str, category: str) -> None:
        """EVT-023: a reporter filed an abuse or safety report."""
        self._emit("report_submitted", EVT_REPORT_SUBMITTED, user_id, category=category)

    def safety_flag_raised(self, *, user_id: str, category: str, status: str) -> None:
        """EVT-024: the safety check held or blocked a message."""
        self._emit(
            "safety_flag_raised",
            EVT_SAFETY_FLAG_RAISED,
            user_id,
            category=category,
            status=status,
        )

    def crisis_resource_shown(self, *, user_id: str, category: str) -> None:
        """EVT-025: the self-harm path surfaces crisis resources to the participant."""
        self._emit(
            "crisis_resource_shown",
            EVT_CRISIS_RESOURCE_SHOWN,
            user_id,
            category=category,
        )


__all__ = [
    "EVT_CRISIS_RESOURCE_SHOWN",
    "EVT_REPORT_SUBMITTED",
    "EVT_SAFETY_FLAG_RAISED",
    "SafetyAnalytics",
]
