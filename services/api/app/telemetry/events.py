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
``event_id`` for each emission and the taxonomy name the worker validates. The
catalog also fixes each event's declared key properties, so a payload that drifts
from ``analytics.md`` is rejected before publication. An identifier that looks
like an email, a display name, or a message body never enters an event
(``services/api/AGENTS.md``).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from app.telemetry.jobs import ANALYTICS_INGEST_TOPIC, JobQueue

logger = logging.getLogger("app.telemetry")


@dataclass(frozen=True, slots=True)
class AnalyticsEventDefinition:
    """One analytics.md taxonomy row: the event name, the feature, and its key properties."""

    name: str
    feature: str
    properties: tuple[str, ...]


def _event(name: str, feature: str, *properties: str) -> AnalyticsEventDefinition:
    """Build one catalog row; the properties are the analytics.md key-property column."""
    return AnalyticsEventDefinition(name=name, feature=feature, properties=properties)


# analytics.md "Event Taxonomy": the taxonomy id -> the row the worker validates.
ANALYTICS_EVENTS: Mapping[str, AnalyticsEventDefinition] = {
    "EVT-001": _event("account_created", "FEAT-001", "locale"),
    "EVT-002": _event("age_attested", "FEAT-001", "status"),
    "EVT-003": _event("shadow_created", "FEAT-001", "tone"),
    "EVT-004": _event("profile_completed", "FEAT-001", "locale"),
    "EVT-005": _event("invite_sent", "FEAT-003", "status"),
    "EVT-006": _event("friend_request_received", "FEAT-003", "status"),
    "EVT-007": _event("friend_request_accepted", "FEAT-003", "shadowConsent"),
    "EVT-008": _event("shadow_consent_granted", "FEAT-003", "shadowConsent"),
    "EVT-009": _event("thread_opened", "FEAT-004", "kind"),
    "EVT-010": _event("shadow_message_sent", "FEAT-004", "kind"),
    "EVT-011": _event("thread_resolved", "FEAT-004", "kind"),
    "EVT-012": _event("takeover_started", "FEAT-004", "kind"),
    "EVT-013": _event("override_recorded", "FEAT-008", "category", "riskLevel"),
    "EVT-014": _event(
        "action_proposed", "FEAT-006", "category", "riskLevel", "costCents"
    ),
    "EVT-015": _event("action_approved", "FEAT-007", "category", "riskLevel"),
    "EVT-016": _event("action_denied", "FEAT-007", "category", "riskLevel"),
    "EVT-017": _event(
        "action_executed", "FEAT-006", "category", "targetService", "costCents"
    ),
    "EVT-018": _event("action_failed", "FEAT-006", "category", "status"),
    "EVT-019": _event("action_undone", "FEAT-008", "category", "status"),
    "EVT-020": _event("connection_linked", "FEAT-006", "provider"),
    "EVT-021": _event("connection_revoked", "FEAT-006", "provider"),
    "EVT-022": _event("consent_withdrawn", "FEAT-010", "shadowConsent"),
    "EVT-023": _event("report_submitted", "FEAT-010", "category"),
    "EVT-024": _event("safety_flag_raised", "FEAT-011", "category", "status"),
    "EVT-025": _event("crisis_resource_shown", "FEAT-011", "category"),
    "EVT-026": _event("report_resolved", "FEAT-014", "status"),
    "EVT-027": _event(
        "policy_rule_changed", "FEAT-005", "actionCategory", "decision", "scopeType"
    ),
    "EVT-028": _event("disclosure_rendered", "FEAT-009", "kind"),
    "EVT-029": _event("model_call_completed", "FEAT-004", "status", "modelVersion"),
    "EVT-030": _event("memory_corrected", "FEAT-002", "kind"),
    "EVT-031": _event("digest_viewed", "FEAT-012", "digestHour"),
    "EVT-032": _event("admin_case_opened", "FEAT-014", "status", "category"),
    "EVT-033": _event("data_copy_requested", "FEAT-015"),
    "EVT-034": _event("account_deletion_requested", "FEAT-015"),
    "EVT-035": _event("thread_paused", "FEAT-004", "cause"),
    "EVT-036": _event("thread_resumed", "FEAT-004", "cause"),
    "EVT-037": _event("friendship_revoked", "FEAT-003"),
    "EVT-038": _event("voice_updated", "FEAT-013", "scope", "tone"),
    "EVT-039": _event("intent_received", "FEAT-004"),
    "EVT-040": _event("thread_proposal_shown", "FEAT-004", "status"),
    "EVT-041": _event("thread_proposal_confirmed", "FEAT-004", "status"),
    "EVT-042": _event("thread_proposal_cancelled", "FEAT-004", "status"),
    "EVT-043": _event("thread_spawned", "FEAT-004", "kind"),
    "EVT-044": _event("thread_outcome_returned", "FEAT-004", "status"),
}

# The two lookup directions over the same rows; clients resolve either the id or the name.
ANALYTICS_EVENT_NAMES: Mapping[str, str] = {
    event_id: definition.name for event_id, definition in ANALYTICS_EVENTS.items()
}
ANALYTICS_EVENT_IDS: Mapping[str, str] = {
    definition.name: event_id for event_id, definition in ANALYTICS_EVENTS.items()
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
        definition = ANALYTICS_EVENTS.get(event_id)
        if definition is None:
            raise ValueError(f"unknown analytics event: {event_id}")
        self._validate_properties(definition, properties)
        value = f"evt-{uuid4().hex}"
        event: dict[str, Any] = {
            "event_id": value,
            "name": definition.name,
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

    @staticmethod
    def _validate_properties(
        definition: AnalyticsEventDefinition, properties: Mapping[str, Any]
    ) -> None:
        """Reject a payload whose keys drift from the properties analytics.md declares."""
        declared = set(definition.properties)
        supplied = set(properties)
        if supplied == declared:
            return
        missing = sorted(declared - supplied)
        unexpected = sorted(supplied - declared)
        raise ValueError(
            f"the {definition.name} payload does not match its declared properties "
            f"(missing={missing}, unexpected={unexpected})"
        )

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
    "ANALYTICS_EVENTS",
    "ANALYTICS_EVENT_IDS",
    "ANALYTICS_EVENT_NAMES",
    "AnalyticsEmitter",
    "AnalyticsEventDefinition",
    "AnalyticsPlatform",
    "AnalyticsSurface",
]
