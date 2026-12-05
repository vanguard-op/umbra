"""Analytics emission for the account events (EVT-001 to EVT-004).

Events are emitted only after the account row exists, so nothing fires from the
age gate before the owner accepts the privacy notice (analytics.md governance).
The dispatcher carries the common envelope the taxonomy names and the key
properties each event declares; it never carries an email or a free-text field.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Protocol

logger = logging.getLogger("app.analytics")

EVENT_ACCOUNT_CREATED = "EVT-001"
EVENT_AGE_ATTESTED = "EVT-002"
EVENT_SHADOW_CREATED = "EVT-003"
EVENT_PROFILE_COMPLETED = "EVT-004"

_EVENT_NAMES = {
    EVENT_ACCOUNT_CREATED: "account_created",
    EVENT_AGE_ATTESTED: "age_attested",
    EVENT_SHADOW_CREATED: "shadow_created",
    EVENT_PROFILE_COMPLETED: "profile_completed",
}


class AnalyticsEmitter(Protocol):
    """Boundary for product analytics; tests replace it with a recorder."""

    def emit(
        self,
        event_id: str,
        *,
        user_id: str,
        session_id: str | None,
        locale: str,
        properties: dict[str, object],
    ) -> None: ...


class LogAnalyticsEmitter:
    """Write each event as one structured record the collector can ship."""

    def __init__(self, *, app_version: str, platform: str = "api") -> None:
        self._app_version = app_version
        self._platform = platform

    def emit(
        self,
        event_id: str,
        *,
        user_id: str,
        session_id: str | None,
        locale: str,
        properties: dict[str, object],
    ) -> None:
        payload = {
            "eventId": event_id,
            "event": _EVENT_NAMES.get(event_id, event_id),
            "occurredAt": datetime.now(UTC).isoformat(),
            "userId": user_id,
            "anonymousId": None,
            "sessionId": session_id,
            "platform": self._platform,
            "appVersion": self._app_version,
            "locale": locale,
            **properties,
        }
        logger.info("analytics event", extra={"analytics": payload})
