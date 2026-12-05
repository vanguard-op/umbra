"""The analytics event emitter: publish product events to the analytics worker.

The API emits the events ``docs/Umbra/analytics.md`` declares through this
emitter. It carries the common envelope and the event-specific payload the
worker validates, then publishes one ``analytics.ingest`` job on the internal
queue (``app/telemetry/jobs.py``). The event id in the payload is the worker's
effect key, so a redelivered job cannot store the same event twice.

Analytics is best-effort: :meth:`AnalyticsEmitter.emit` schedules publication and
returns immediately, so a slow or unavailable queue never fails the product
action that produced the event. A failed publish is logged with its event name
and dropped; the domain action has already committed. Call :meth:`drain` when a
caller (a shutdown hook or a test) must observe the published jobs.

The taxonomy ids (``EVT-###``) name the event; the payload carries a fresh
``event_id`` for each emission and the taxonomy name the worker validates. An
identifier that looks like an email, a display name, or a message body never
enters an event (``services/api/AGENTS.md``).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from app.telemetry.jobs import ANALYTICS_INGEST_TOPIC, JobQueue

logger = logging.getLogger("app.telemetry")

# analytics.md: the taxonomy id -> the event name the worker validates.
ANALYTICS_EVENT_NAMES: Mapping[str, str] = {
    "EVT-001": "account_created",
    "EVT-002": "age_attested",
    "EVT-003": "shadow_created",
    "EVT-004": "profile_completed",
    "EVT-005": "invite_sent",
    "EVT-006": "friend_request_received",
    "EVT-007": "friend_request_accepted",
    "EVT-008": "shadow_consent_granted",
    "EVT-009": "thread_opened",
    "EVT-010": "shadow_message_sent",
    "EVT-011": "thread_resolved",
    "EVT-012": "takeover_started",
    "EVT-013": "override_recorded",
    "EVT-014": "action_proposed",
    "EVT-015": "action_approved",
    "EVT-016": "action_denied",
    "EVT-017": "action_executed",
    "EVT-018": "action_failed",
    "EVT-019": "action_undone",
    "EVT-020": "connection_linked",
    "EVT-021": "connection_revoked",
    "EVT-022": "consent_withdrawn",
    "EVT-023": "report_submitted",
    "EVT-024": "safety_flag_raised",
    "EVT-025": "crisis_resource_shown",
    "EVT-026": "report_resolved",
    "EVT-027": "policy_rule_changed",
    "EVT-028": "disclosure_rendered",
    "EVT-029": "model_call_completed",
    "EVT-030": "quality_feedback_submitted",
    "EVT-031": "digest_viewed",
    "EVT-032": "admin_case_opened",
}


class AnalyticsPlatform(StrEnum):
    """The device class the event came from; the schema fixes these three."""

    WEB = "web"
    IOS = "ios"
    ANDROID = "android"


class AnalyticsSurface(StrEnum):
    """Where the event was produced. Two surfaces never emit product events."""

    PRODUCT = "product"
    AGE_GATE = "age_gate"
    INVITE = "invite"


def _timestamp(at: datetime) -> str:
    """Render the UTC instant with the milliseconds the event schema requires."""
    instant = at if at.tzinfo is not None else at.replace(tzinfo=UTC)
    return (
        instant.astimezone(UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


class AnalyticsEmitter:
    """Publish the product events the taxonomy names on the analytics topic."""

    def __init__(
        self,
        queue: JobQueue,
        *,
        app_version: str,
        platform: AnalyticsPlatform = AnalyticsPlatform.WEB,
        anonymous_id: str = "server",
    ) -> None:
        self._queue = queue
        self._app_version = app_version
        self._platform = platform
        self._anonymous_id = anonymous_id
        self._pending: set[asyncio.Task[None]] = set()

    def emit(
        self,
        event_id: str,
        *,
        user_id: str,
        session_id: str | None,
        locale: str,
        properties: Mapping[str, Any],
        correlation_id: str | None = None,
        platform: AnalyticsPlatform | None = None,
        occurred_at: datetime | None = None,
        consent_granted: bool = True,
        surface: AnalyticsSurface = AnalyticsSurface.PRODUCT,
    ) -> None:
        """Schedule one event for publication.

        The taxonomy id selects the event name; each emission carries a fresh
        payload event id that becomes the worker's effect key.
        """
        event, event_id_value = self._build(
            event_id,
            user_id=user_id,
            session_id=session_id,
            locale=locale,
            properties=properties,
            correlation_id=correlation_id,
            platform=platform,
            occurred_at=occurred_at,
        )
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            logger.warning(
                "analytics event dropped outside an event loop",
                extra={"eventName": event["name"]},
            )
            return
        task = loop.create_task(
            self._publish(
                job_id=f"analytics:{event_id_value}",
                event=event,
                occurred_at=occurred_at,
                consent_granted=consent_granted,
                surface=surface,
            )
        )
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    async def publish(
        self,
        event_id: str,
        *,
        user_id: str,
        session_id: str | None,
        locale: str,
        properties: Mapping[str, Any],
        correlation_id: str | None = None,
        platform: AnalyticsPlatform | None = None,
        occurred_at: datetime | None = None,
        consent_granted: bool = True,
        surface: AnalyticsSurface = AnalyticsSurface.PRODUCT,
    ) -> str:
        """Publish one event and await the queue write."""
        event, event_id_value = self._build(
            event_id,
            user_id=user_id,
            session_id=session_id,
            locale=locale,
            properties=properties,
            correlation_id=correlation_id,
            platform=platform,
            occurred_at=occurred_at,
        )
        await self._publish(
            job_id=f"analytics:{event_id_value}",
            event=event,
            occurred_at=occurred_at,
            consent_granted=consent_granted,
            surface=surface,
        )
        return event_id_value

    async def drain(self) -> None:
        """Wait for every scheduled publication to finish."""
        pending = list(self._pending)
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    def _build(
        self,
        event_id: str,
        *,
        user_id: str,
        session_id: str | None,
        locale: str,
        properties: Mapping[str, Any],
        correlation_id: str | None,
        platform: AnalyticsPlatform | None,
        occurred_at: datetime | None,
    ) -> tuple[dict[str, Any], str]:
        name = ANALYTICS_EVENT_NAMES.get(event_id)
        if name is None:
            raise ValueError(f"unknown analytics event: {event_id}")
        value = f"evt-{uuid4().hex}"
        event: dict[str, Any] = {
            "event_id": value,
            "name": name,
            "occurred_at": _timestamp(occurred_at or datetime.now(UTC)),
            "user_id": user_id,
            "anonymous_id": self._anonymous_id,
            "session_id": session_id or self._anonymous_id,
            "platform": (platform or self._platform).value,
            "app_version": self._app_version,
            "locale": locale,
            "payload": dict(properties),
        }
        if correlation_id is not None:
            event["correlation_id"] = correlation_id
        return event, value

    async def _publish(
        self,
        *,
        job_id: str,
        event: dict[str, Any],
        occurred_at: datetime | None,
        consent_granted: bool,
        surface: AnalyticsSurface,
    ) -> None:
        try:
            await self._queue.publish(
                topic=ANALYTICS_INGEST_TOPIC,
                job_id=job_id,
                payload={
                    "consentGranted": consent_granted,
                    "surface": surface.value,
                    "event": event,
                },
                occurred_at=occurred_at or datetime.now(UTC),
                correlation_id=event.get("correlation_id"),
            )
        except Exception as exc:
            # Analytics is best-effort: the product action already committed.
            logger.warning(
                "analytics event was not published",
                extra={
                    "eventName": event["name"],
                    "errorType": type(exc).__name__,
                },
            )


__all__ = [
    "ANALYTICS_EVENT_NAMES",
    "AnalyticsEmitter",
    "AnalyticsPlatform",
    "AnalyticsSurface",
]
