"""Analytics worker: validate events before the warehouse (EVT-001..EVT-044).

The handler is the ingestion boundary ``docs/Umbra/analytics.md`` describes. It
accepts one product event, validates the common envelope and the event-specific
payload before anything is written, applies the governance rules, and forwards
the accepted event to the warehouse sink.

Governance enforced here:

* **Consent gating.** A product event is suppressed until the producer reports
  that the owner accepted the privacy notice; no event fires from the age gate or
  the invite page, whatever the producer sends.
* **Pseudonymous identifiers.** ``user_id`` is taken from the event's
  pseudonymous identifier and is never derived from an email, a display name, or
  content. An identifier that looks like an email is rejected.
* **No personal data.** An email-address-shaped value, a whitespace-bearing or
  long free-text value, or a field named for identity or content is rejected
  before the payload reaches the warehouse.
* **Sampling.** High-volume delivery events are kept at 10%; the decision is
  deterministic per event id, so a redelivery makes the same choice. Every event
  a conversion funnel uses is unsampled.

An invalid event is dead-lettered with its validation paths and never reaches the
warehouse. A warehouse timeout or 5xx is retried; a 4xx rejection is terminal.
Duplicate suppression is the shared effect key.
"""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, Protocol

import httpx
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
)
from pydantic.alias_generators import to_camel

from workers.envelope import Envelope
from workers.idempotency import EffectKeyGuard
from workers.retry import RetryableJobError, TerminalJobError

ANALYTICS_INGEST_TOPIC = "analytics.ingest"

# analytics.md: "high-volume delivery events are sampled at 10%; conversion
# funnels use unsampled events." These two fire once per delivered message or
# rendering and belong to no funnel; every funnel step stays unsampled.
DELIVERY_SAMPLE_RATE = 0.1
HIGH_VOLUME_DELIVERY_EVENTS = frozenset(
    {
        "shadow_message_sent",
        "disclosure_rendered",
    }
)


# -- Schema vocabulary (packages/core/src/telemetry/schema.json) --------------

Identifier = Annotated[
    str, StringConstraints(min_length=1, max_length=128, pattern=r"^\S+$")
]
Value = Annotated[str, StringConstraints(min_length=1, max_length=64, pattern=r"^\S+$")]
Locale = Annotated[
    str,
    StringConstraints(
        min_length=2,
        max_length=35,
        pattern=r"^[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$",
    ),
]
Timestamp = Annotated[
    str,
    StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"),
]
CostCents = Annotated[int, Field(ge=0, le=100_000_000)]
DigestHour = Annotated[int, Field(ge=0, le=23)]


class Platform(StrEnum):
    WEB = "web"
    IOS = "ios"
    ANDROID = "android"


class Tone(StrEnum):
    PLAIN = "plain"
    WARM = "warm"
    FORMAL = "formal"


class PauseCause(StrEnum):
    OWNER = "owner"
    SAFETY = "safety"
    PROVIDER = "provider"


class VoiceScope(StrEnum):
    SHADOW = "shadow"
    FRIENDSHIP = "friendship"


class ShadowConsent(StrEnum):
    NONE = "none"
    ONE_TIME = "one_time"
    PERSISTENT = "persistent"


class ThreadKind(StrEnum):
    SHADOW_SHADOW = "shadow_shadow"
    OWNER_SHADOW = "owner_shadow"


class MemoryKind(StrEnum):
    PREFERENCE = "preference"
    BOUNDARY = "boundary"
    RELATIONSHIP = "relationship"
    FACT = "fact"


class ActionCategory(StrEnum):
    MESSAGING = "messaging"
    SCHEDULING = "scheduling"
    PURCHASE = "purchase"
    DATA_SHARE = "data_share"


class ActionStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    DENIED = "denied"
    EXECUTED = "executed"
    FAILED = "failed"
    UNDONE = "undone"
    CANCELLED = "cancelled"


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Provider(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    STRIPE = "stripe"


class ReportCategory(StrEnum):
    HARASSMENT = "harassment"
    IMPERSONATION = "impersonation"
    SEXUAL = "sexual"
    SELF_HARM = "self_harm"
    SPAM = "spam"
    PRIVACY = "privacy"


class ReportStatus(StrEnum):
    OPEN = "open"
    TRIAGED = "triaged"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class PolicyScopeType(StrEnum):
    GLOBAL = "global"
    CATEGORY = "category"
    RELATIONSHIP = "relationship"
    GROUP = "group"


class PolicyActionCategory(StrEnum):
    MESSAGING = "messaging"
    SCHEDULING = "scheduling"
    PURCHASES = "purchases"
    DATA_SHARING = "data_sharing"


class PolicyDecision(StrEnum):
    ALLOW = "allow"
    ASK = "ask"
    BLOCK = "block"


class EventName(StrEnum):
    ACCOUNT_CREATED = "account_created"
    AGE_ATTESTED = "age_attested"
    SHADOW_CREATED = "shadow_created"
    PROFILE_COMPLETED = "profile_completed"
    INVITE_SENT = "invite_sent"
    FRIEND_REQUEST_RECEIVED = "friend_request_received"
    FRIEND_REQUEST_ACCEPTED = "friend_request_accepted"
    SHADOW_CONSENT_GRANTED = "shadow_consent_granted"
    THREAD_OPENED = "thread_opened"
    SHADOW_MESSAGE_SENT = "shadow_message_sent"
    THREAD_RESOLVED = "thread_resolved"
    TAKEOVER_STARTED = "takeover_started"
    OVERRIDE_RECORDED = "override_recorded"
    ACTION_PROPOSED = "action_proposed"
    ACTION_APPROVED = "action_approved"
    ACTION_DENIED = "action_denied"
    ACTION_EXECUTED = "action_executed"
    ACTION_FAILED = "action_failed"
    ACTION_UNDONE = "action_undone"
    CONNECTION_LINKED = "connection_linked"
    CONNECTION_REVOKED = "connection_revoked"
    CONSENT_WITHDRAWN = "consent_withdrawn"
    REPORT_SUBMITTED = "report_submitted"
    SAFETY_FLAG_RAISED = "safety_flag_raised"
    CRISIS_RESOURCE_SHOWN = "crisis_resource_shown"
    REPORT_RESOLVED = "report_resolved"
    POLICY_RULE_CHANGED = "policy_rule_changed"
    DISCLOSURE_RENDERED = "disclosure_rendered"
    MODEL_CALL_COMPLETED = "model_call_completed"
    MEMORY_CORRECTED = "memory_corrected"
    DIGEST_VIEWED = "digest_viewed"
    ADMIN_CASE_OPENED = "admin_case_opened"
    DATA_COPY_REQUESTED = "data_copy_requested"
    ACCOUNT_DELETION_REQUESTED = "account_deletion_requested"
    THREAD_PAUSED = "thread_paused"
    THREAD_RESUMED = "thread_resumed"
    FRIENDSHIP_REVOKED = "friendship_revoked"
    VOICE_UPDATED = "voice_updated"
    INTENT_RECEIVED = "intent_received"
    THREAD_PROPOSAL_SHOWN = "thread_proposal_shown"
    THREAD_PROPOSAL_CONFIRMED = "thread_proposal_confirmed"
    THREAD_PROPOSAL_CANCELLED = "thread_proposal_cancelled"
    THREAD_SPAWNED = "thread_spawned"
    THREAD_OUTCOME_RETURNED = "thread_outcome_returned"


class _Payload(BaseModel):
    """An event-specific payload; unknown fields are always rejected."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        alias_generator=to_camel,
        populate_by_name=True,
    )


class AccountCreatedPayload(_Payload):
    locale: Locale


class AgeAttestedPayload(_Payload):
    status: Value


class ShadowCreatedPayload(_Payload):
    tone: Tone


class ProfileCompletedPayload(_Payload):
    locale: Locale


class InviteSentPayload(_Payload):
    status: Value


class FriendRequestReceivedPayload(_Payload):
    status: Value


class FriendRequestAcceptedPayload(_Payload):
    shadow_consent: ShadowConsent


class ShadowConsentGrantedPayload(_Payload):
    shadow_consent: ShadowConsent


class ThreadOpenedPayload(_Payload):
    kind: ThreadKind


class ShadowMessageSentPayload(_Payload):
    kind: ThreadKind


class ThreadResolvedPayload(_Payload):
    kind: ThreadKind


class TakeoverStartedPayload(_Payload):
    kind: ThreadKind


class OverrideRecordedPayload(_Payload):
    category: ActionCategory
    risk_level: RiskLevel


class ActionProposedPayload(_Payload):
    category: ActionCategory
    risk_level: RiskLevel
    cost_cents: CostCents


class ActionApprovedPayload(_Payload):
    category: ActionCategory
    risk_level: RiskLevel


class ActionDeniedPayload(_Payload):
    category: ActionCategory
    risk_level: RiskLevel


class ActionExecutedPayload(_Payload):
    category: ActionCategory
    target_service: Value
    cost_cents: CostCents


class ActionFailedPayload(_Payload):
    category: ActionCategory
    status: ActionStatus


class ActionUndonePayload(_Payload):
    category: ActionCategory
    status: ActionStatus


class ConnectionLinkedPayload(_Payload):
    provider: Provider


class ConnectionRevokedPayload(_Payload):
    provider: Provider


class ConsentWithdrawnPayload(_Payload):
    shadow_consent: ShadowConsent


class ReportSubmittedPayload(_Payload):
    category: ReportCategory


class SafetyFlagRaisedPayload(_Payload):
    category: ReportCategory
    status: Value


class CrisisResourceShownPayload(_Payload):
    category: ReportCategory


class ReportResolvedPayload(_Payload):
    status: ReportStatus


class PolicyRuleChangedPayload(_Payload):
    action_category: PolicyActionCategory
    decision: PolicyDecision
    scope_type: PolicyScopeType


class DisclosureRenderedPayload(_Payload):
    kind: Value


class ModelCallCompletedPayload(_Payload):
    status: Value
    model_version: Value


class MemoryCorrectedPayload(_Payload):
    kind: MemoryKind


class DigestViewedPayload(_Payload):
    digest_hour: DigestHour


class AdminCaseOpenedPayload(_Payload):
    status: ReportStatus
    category: ReportCategory


class DataCopyRequestedPayload(_Payload):
    pass


class AccountDeletionRequestedPayload(_Payload):
    pass


class ThreadPausedPayload(_Payload):
    cause: PauseCause


class ThreadResumedPayload(_Payload):
    cause: PauseCause


class FriendshipRevokedPayload(_Payload):
    pass


class VoiceUpdatedPayload(_Payload):
    scope: VoiceScope
    tone: Tone


class IntentReceivedPayload(_Payload):
    pass


class ThreadProposalShownPayload(_Payload):
    status: Value


class ThreadProposalConfirmedPayload(_Payload):
    status: Value


class ThreadProposalCancelledPayload(_Payload):
    status: Value


class ThreadSpawnedPayload(_Payload):
    kind: ThreadKind


class ThreadOutcomeReturnedPayload(_Payload):
    status: Value


PAYLOAD_MODELS: Mapping[EventName, type[_Payload]] = {
    EventName.ACCOUNT_CREATED: AccountCreatedPayload,
    EventName.AGE_ATTESTED: AgeAttestedPayload,
    EventName.SHADOW_CREATED: ShadowCreatedPayload,
    EventName.PROFILE_COMPLETED: ProfileCompletedPayload,
    EventName.INVITE_SENT: InviteSentPayload,
    EventName.FRIEND_REQUEST_RECEIVED: FriendRequestReceivedPayload,
    EventName.FRIEND_REQUEST_ACCEPTED: FriendRequestAcceptedPayload,
    EventName.SHADOW_CONSENT_GRANTED: ShadowConsentGrantedPayload,
    EventName.THREAD_OPENED: ThreadOpenedPayload,
    EventName.SHADOW_MESSAGE_SENT: ShadowMessageSentPayload,
    EventName.THREAD_RESOLVED: ThreadResolvedPayload,
    EventName.TAKEOVER_STARTED: TakeoverStartedPayload,
    EventName.OVERRIDE_RECORDED: OverrideRecordedPayload,
    EventName.ACTION_PROPOSED: ActionProposedPayload,
    EventName.ACTION_APPROVED: ActionApprovedPayload,
    EventName.ACTION_DENIED: ActionDeniedPayload,
    EventName.ACTION_EXECUTED: ActionExecutedPayload,
    EventName.ACTION_FAILED: ActionFailedPayload,
    EventName.ACTION_UNDONE: ActionUndonePayload,
    EventName.CONNECTION_LINKED: ConnectionLinkedPayload,
    EventName.CONNECTION_REVOKED: ConnectionRevokedPayload,
    EventName.CONSENT_WITHDRAWN: ConsentWithdrawnPayload,
    EventName.REPORT_SUBMITTED: ReportSubmittedPayload,
    EventName.SAFETY_FLAG_RAISED: SafetyFlagRaisedPayload,
    EventName.CRISIS_RESOURCE_SHOWN: CrisisResourceShownPayload,
    EventName.REPORT_RESOLVED: ReportResolvedPayload,
    EventName.POLICY_RULE_CHANGED: PolicyRuleChangedPayload,
    EventName.DISCLOSURE_RENDERED: DisclosureRenderedPayload,
    EventName.MODEL_CALL_COMPLETED: ModelCallCompletedPayload,
    EventName.MEMORY_CORRECTED: MemoryCorrectedPayload,
    EventName.DIGEST_VIEWED: DigestViewedPayload,
    EventName.ADMIN_CASE_OPENED: AdminCaseOpenedPayload,
    EventName.DATA_COPY_REQUESTED: DataCopyRequestedPayload,
    EventName.ACCOUNT_DELETION_REQUESTED: AccountDeletionRequestedPayload,
    EventName.THREAD_PAUSED: ThreadPausedPayload,
    EventName.THREAD_RESUMED: ThreadResumedPayload,
    EventName.FRIENDSHIP_REVOKED: FriendshipRevokedPayload,
    EventName.VOICE_UPDATED: VoiceUpdatedPayload,
    EventName.INTENT_RECEIVED: IntentReceivedPayload,
    EventName.THREAD_PROPOSAL_SHOWN: ThreadProposalShownPayload,
    EventName.THREAD_PROPOSAL_CONFIRMED: ThreadProposalConfirmedPayload,
    EventName.THREAD_PROPOSAL_CANCELLED: ThreadProposalCancelledPayload,
    EventName.THREAD_SPAWNED: ThreadSpawnedPayload,
    EventName.THREAD_OUTCOME_RETURNED: ThreadOutcomeReturnedPayload,
}

_EVENTS_REQUIRING_CORRELATION = frozenset(
    {
        EventName.MODEL_CALL_COMPLETED,
        EventName.MEMORY_CORRECTED,
    }
)


class TelemetryEvent(BaseModel):
    """One product event envelope and its event-specific payload."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: Identifier
    name: EventName
    occurred_at: Timestamp
    user_id: Identifier
    anonymous_id: Identifier
    session_id: Identifier
    platform: Platform
    app_version: Value
    locale: Locale
    correlation_id: Identifier | None = None
    payload: dict[str, Any]


class ConsentSurface(StrEnum):
    """Where the event was produced. Two surfaces never emit product events."""

    PRODUCT = "product"
    AGE_GATE = "age_gate"
    INVITE = "invite"


class AnalyticsIngestPayload(BaseModel):
    """The internal queue payload for one analytics event.

    ``consentGranted`` is the producer's statement that the owner accepted the
    privacy notice. ``surface`` names the producing surface so a stray age-gate or
    invite-page event is suppressed at ingestion as well as at the client.
    """

    model_config = ConfigDict(
        extra="forbid",
        alias_generator=to_camel,
        populate_by_name=True,
    )

    consent_granted: bool
    surface: ConsentSurface = ConsentSurface.PRODUCT
    event: dict[str, Any]


# -- Personal-data scan -------------------------------------------------------

_EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
)

# Field names that carry identity or conversation content. The schema already
# rejects unknown fields; this scan gives a distinct failure and catches a field
# that slipped into an event definition during review.
_FORBIDDEN_KEY_TOKENS = frozenset(
    {
        "address",
        "body",
        "comment",
        "comments",
        "content",
        "contents",
        "description",
        "detail",
        "details",
        "email",
        "emailaddress",
        "firstname",
        "freeform",
        "freetext",
        "fullname",
        "mail",
        "memory",
        "message",
        "messages",
        "name",
        "names",
        "note",
        "notes",
        "phone",
        "subject",
        "text",
        "transcript",
        "username",
    }
)

_TOKEN_SPLIT = re.compile(r"[^A-Za-z0-9]+")
_CAMEL_SPLIT = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def _key_tokens(key: str) -> set[str]:
    spaced = _CAMEL_SPLIT.sub("_", key)
    return {token.lower() for token in _TOKEN_SPLIT.split(spaced) if token}


def find_personal_data(value: Any, path: str = "/payload") -> str | None:
    """Return the path of the first personal-data-shaped value, or ``None``."""
    if isinstance(value, str):
        if (
            _EMAIL_PATTERN.search(value)
            or any(character.isspace() for character in value)
            or len(value) > 64
        ):
            return path
        return None
    if isinstance(value, Mapping):
        for key, child in value.items():
            if _key_tokens(str(key)) & _FORBIDDEN_KEY_TOKENS:
                return f"{path}/{key}"
            found = find_personal_data(child, f"{path}/{key}")
            if found is not None:
                return found
        return None
    if isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            found = find_personal_data(child, f"{path}/{index}")
            if found is not None:
                return found
    return None


# -- Warehouse boundary -------------------------------------------------------


class WarehouseSink(Protocol):
    """The analytics warehouse boundary."""

    async def write(self, event: TelemetryEvent) -> None: ...


class WarehouseUnavailable(Exception):
    """A transient warehouse failure worth another attempt."""


class WarehouseRejected(Exception):
    """A warehouse rejection that no retry can fix."""


class HttpWarehouseSink:
    """Write accepted events to the internal analytics ingestion endpoint."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout_seconds: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._transport = transport

    async def write(self, event: TelemetryEvent) -> None:
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    f"{self._base_url}/v1/events",
                    json=event.model_dump(mode="json"),
                )
        except httpx.HTTPError as exc:
            raise WarehouseUnavailable("the warehouse did not answer") from exc
        if 200 <= response.status_code < 300:
            return
        # A timeout, a rate limit, or a 5xx is retryable; every other rejection
        # is terminal (``services/workers/AGENTS.md``).
        if response.status_code in {408, 425, 429} or response.status_code >= 500:
            raise WarehouseUnavailable("the warehouse is temporarily unavailable")
        raise WarehouseRejected("the warehouse rejected the event")


# -- Typed job settings -------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AnalyticsJobSettings:
    """Warehouse endpoint and the sampling rate analytics.md fixes."""

    warehouse_url: str | None = None
    warehouse_timeout_seconds: float = 5.0
    delivery_sample_rate: float = DELIVERY_SAMPLE_RATE

    def __post_init__(self) -> None:
        if not 0 <= self.delivery_sample_rate <= 1:
            raise ValueError("delivery_sample_rate must be between 0 and 1")


# -- Handler ------------------------------------------------------------------


def _describe_validation(exc: ValidationError) -> str:
    """Render validation paths without the rejected values."""
    details: list[str] = []
    for error in exc.errors(include_url=False, include_input=False)[:5]:
        path = "/".join(str(part) for part in error["loc"]) or "/"
        details.append(f"{path}:{error['type']}")
    return ", ".join(details)


def _deterministic_keep(event: TelemetryEvent, rate: float) -> bool:
    """Keep a high-volume event at ``rate`` with a stable per-event decision."""
    if rate >= 1:
        return True
    if rate <= 0:
        return False
    digest = hashlib.sha256(event.event_id.encode("utf-8")).digest()
    draw = int.from_bytes(digest[:8], "big") / 2**64
    return draw < rate


class AnalyticsJobs:
    """The ingestion handler for the analytics topic."""

    def __init__(
        self,
        *,
        settings: AnalyticsJobSettings,
        guard: EffectKeyGuard,
        warehouse: WarehouseSink | None = None,
        sample_decision: Callable[[TelemetryEvent], bool] | None = None,
        clock: Callable[[], datetime] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings
        self._guard = guard
        self._warehouse = warehouse
        if self._warehouse is None and settings.warehouse_url:
            self._warehouse = HttpWarehouseSink(
                settings.warehouse_url,
                timeout_seconds=settings.warehouse_timeout_seconds,
            )
        self._sample_decision = sample_decision
        self._clock = clock or (lambda: datetime.now(UTC))
        self._logger = logger or logging.getLogger("workers.analytics")

    def handlers(self) -> Mapping[str, Callable[[Envelope], Any]]:
        """The topic-to-handler mapping the process wires into its registry."""
        return {ANALYTICS_INGEST_TOPIC: self.handle_ingest}

    async def handle_ingest(self, envelope: Envelope) -> None:
        """Validate and record one analytics event (EVT-001..EVT-044)."""
        try:
            payload = AnalyticsIngestPayload.model_validate(dict(envelope.payload))
        except ValidationError as exc:
            raise TerminalJobError(
                f"the analytics payload does not match the declared shape "
                f"({_describe_validation(exc)})"
            ) from exc

        # Consent gating and the two suppressed surfaces are checked before any
        # schema work: no product event exists from an unconsented client, the
        # age gate, or the invite page (analytics.md governance).
        if not payload.consent_granted:
            self._log_suppressed(envelope, reason="consent")
            return
        if payload.surface is not ConsentSurface.PRODUCT:
            self._log_suppressed(envelope, reason=payload.surface.value)
            return

        event = self._validate_event(payload.event)
        personal_data = find_personal_data(event.payload)
        if personal_data is not None:
            raise TerminalJobError(
                f"the analytics payload carries personal data at {personal_data}"
            )
        for field in (
            "event_id",
            "user_id",
            "anonymous_id",
            "session_id",
            "correlation_id",
        ):
            value = getattr(event, field)
            if value is not None and _EMAIL_PATTERN.search(value):
                raise TerminalJobError(
                    f"the analytics identifier {field} is not pseudonymous"
                )

        if event.name in HIGH_VOLUME_DELIVERY_EVENTS:
            keep = (
                self._sample_decision(event)
                if self._sample_decision is not None
                else _deterministic_keep(event, self._settings.delivery_sample_rate)
            )
            if not keep:
                self._logger.info(
                    "analytics event sampled out",
                    extra={
                        "jobId": envelope.job_id,
                        "eventId": event.event_id,
                        "eventName": event.name.value,
                        "sampleRate": self._settings.delivery_sample_rate,
                    },
                )
                return

        if self._warehouse is None:
            raise TerminalJobError("the analytics warehouse is not configured")

        effect_key = f"analytics:ingest:{event.event_id}"
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            self._logger.info(
                "duplicate analytics event acknowledged",
                extra={
                    "jobId": envelope.job_id,
                    "eventId": event.event_id,
                    "result": claim.result,
                },
            )
            return

        try:
            await self._warehouse.write(event)
        except WarehouseRejected as exc:
            await self._guard.complete(effect_key, "failed:rejected")
            raise TerminalJobError("the analytics warehouse rejected the event") from exc
        except (WarehouseUnavailable, TimeoutError, httpx.HTTPError) as exc:
            await self._guard.release(effect_key)
            raise RetryableJobError(
                "the analytics warehouse is unavailable"
            ) from exc
        except Exception as exc:
            # An unknown sink failure is treated as transient: the bounded retry
            # policy dead-letters it rather than losing the event on first failure.
            await self._guard.release(effect_key)
            raise RetryableJobError("the analytics warehouse write failed") from exc

        await self._guard.complete(effect_key, "stored")
        self._logger.info(
            "analytics event stored",
            extra={
                "jobId": envelope.job_id,
                "eventId": event.event_id,
                "eventName": event.name.value,
                "correlationId": envelope.correlation_id,
            },
        )

    def _validate_event(self, payload: Mapping[str, Any]) -> TelemetryEvent:
        try:
            event = TelemetryEvent.model_validate(dict(payload))
        except ValidationError as exc:
            raise TerminalJobError(
                f"the analytics event does not match the event schema "
                f"({_describe_validation(exc)})"
            ) from exc

        if (
            event.name in _EVENTS_REQUIRING_CORRELATION
            and not event.correlation_id
        ):
            raise TerminalJobError(
                "the analytics event requires a correlation_id"
            )

        payload_model = PAYLOAD_MODELS[event.name]
        try:
            validated = payload_model.model_validate(event.payload)
        except ValidationError as exc:
            raise TerminalJobError(
                f"the analytics payload does not match the {event.name.value} "
                f"schema ({_describe_validation(exc)})"
            ) from exc

        # Normalize to the canonical camelCase names the warehouse receives.
        canonical = validated.model_dump(mode="json", by_alias=True)
        return event.model_copy(update={"payload": canonical})

    def _log_suppressed(self, envelope: Envelope, *, reason: str) -> None:
        self._logger.info(
            "analytics event suppressed",
            extra={
                "jobId": envelope.job_id,
                "reason": reason,
            },
        )


__all__ = [
    "ANALYTICS_INGEST_TOPIC",
    "DELIVERY_SAMPLE_RATE",
    "HIGH_VOLUME_DELIVERY_EVENTS",
    "PAYLOAD_MODELS",
    "AnalyticsIngestPayload",
    "AnalyticsJobSettings",
    "AnalyticsJobs",
    "ConsentSurface",
    "EventName",
    "HttpWarehouseSink",
    "TelemetryEvent",
    "WarehouseRejected",
    "WarehouseSink",
    "WarehouseUnavailable",
    "find_personal_data",
]
