"""Analytics events for the admin safety slice (EVT-026, EVT-032).

The taxonomy fixes the payload: ``report_resolved`` carries only the resulting
status, and ``admin_case_opened`` carries the case status and category. No event
carries report detail, a message body, a display name, an email address, or a
resolution reason.
"""

from __future__ import annotations

import logging

from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.admin.analytics")

EVT_REPORT_RESOLVED = "EVT-026"
EVT_ADMIN_CASE_OPENED = "EVT-032"


class AdminAnalytics:
    """Emit the FEAT-014 events with their declared properties."""

    def report_resolved(self, *, actor_id: str, status: str) -> None:
        """EVT-026: a case moves to resolved or dismissed."""
        logger.info(
            "analytics event",
            extra={
                "event": "report_resolved",
                "eventId": EVT_REPORT_RESOLVED,
                "userId": actor_id,
                "correlationId": current_correlation_id(),
                "status": status,
            },
        )

    def case_opened(self, *, actor_id: str, status: str, category: str) -> None:
        """EVT-032: a reviewer opens a case."""
        logger.info(
            "analytics event",
            extra={
                "event": "admin_case_opened",
                "eventId": EVT_ADMIN_CASE_OPENED,
                "userId": actor_id,
                "correlationId": current_correlation_id(),
                "status": status,
                "category": category,
            },
        )


__all__ = [
    "EVT_ADMIN_CASE_OPENED",
    "EVT_REPORT_RESOLVED",
    "AdminAnalytics",
]
