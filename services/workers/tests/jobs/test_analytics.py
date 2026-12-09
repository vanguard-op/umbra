"""Analytics ingestion behavior: validation, consent, sampling, and warehouse.

EVT-001..EVT-044 and the governance rules in ``docs/Umbra/analytics.md``.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import httpx
import pytest
from conftest import FakeWarehouse, analytics_envelope, telemetry_event

from workers.jobs.analytics import (
    PAYLOAD_MODELS,
    AnalyticsJobs,
    EventName,
    HttpWarehouseSink,
    TelemetryEvent,
    WarehouseRejected,
    WarehouseUnavailable,
)
from workers.retry import RetryableJobError, TerminalJobError


def _actions_event(**overrides: object) -> dict[str, object]:
    payload = overrides.pop(
        "payload",
        {
            "category": "scheduling",
            "targetService": "google_calendar",
            "costCents": 0,
        },
    )
    return telemetry_event("action_executed", payload, **overrides)


# -- Acceptance ---------------------------------------------------------------


async def test_a_valid_event_reaches_the_warehouse(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()

    await jobs.handle_ingest(analytics_envelope(telemetry_event()))

    assert len(warehouse.events) == 1
    event = warehouse.events[0]
    assert isinstance(event, TelemetryEvent)
    assert event.name is EventName.ACCOUNT_CREATED
    assert event.user_id == "user-1"
    assert event.payload == {"locale": "en-US"}


async def test_an_accepted_event_writes_through_the_http_sink(
    make_analytics_jobs,
) -> None:
    written: list[dict[str, object]] = []

    def record(request: httpx.Request) -> httpx.Response:
        written.append(json.loads(request.content))
        return httpx.Response(202, json={"accepted": True})

    sink = HttpWarehouseSink(
        "https://warehouse.test",
        timeout_seconds=1.0,
        transport=httpx.MockTransport(record),
    )
    jobs = make_analytics_jobs(sink=sink)

    await jobs.handle_ingest(analytics_envelope(telemetry_event()))

    assert len(written) == 1
    assert written[0]["event_id"] == "event-1"
    assert written[0]["name"] == "account_created"


async def test_pseudo_identifiers_are_used_unchanged(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()

    await jobs.handle_ingest(
        analytics_envelope(
            _actions_event(
                event_id="event-42",
                user_id="pseudonymous-user-42",
                anonymous_id="install-7",
                session_id="session-9",
            )
        )
    )

    event = warehouse.events[0]
    assert isinstance(event, TelemetryEvent)
    assert event.user_id == "pseudonymous-user-42"
    assert event.payload["targetService"] == "google_calendar"


# -- Validation ---------------------------------------------------------------


async def test_an_invalid_payload_is_rejected_and_not_written(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    event = telemetry_event(payload={"locale": "en-US", "unexpected": "value"})

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(event))
    assert warehouse.events == []


async def test_a_missing_envelope_property_is_rejected(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    event = telemetry_event()
    del event["user_id"]

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(event))
    assert warehouse.events == []


async def test_an_unknown_event_name_is_rejected(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    event = telemetry_event("not_a_product_event", {"status": "ok"})

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(event))
    assert warehouse.events == []


async def test_an_email_shaped_value_is_rejected(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    event = _actions_event(
        payload={
            "category": "scheduling",
            "targetService": "dana@example.test",
            "costCents": 0,
        }
    )

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(event))
    assert warehouse.events == []


async def test_a_free_text_value_is_rejected(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    event = _actions_event(
        payload={
            "category": "scheduling",
            "targetService": "a free text target",
            "costCents": 0,
        }
    )

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(event))
    assert warehouse.events == []


async def test_an_email_shaped_identifier_is_rejected(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(
            analytics_envelope(telemetry_event(user_id="dana@example.test"))
        )
    assert warehouse.events == []


async def test_a_model_event_needs_its_correlation_id(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    event = telemetry_event(
        "model_call_completed",
        {"status": "ok", "modelVersion": "model-1"},
    )

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(event))

    written = telemetry_event(
        "model_call_completed",
        {"status": "ok", "modelVersion": "model-1"},
        correlation_id="correlation-9",
    )
    await jobs.handle_ingest(analytics_envelope(written))
    assert len(warehouse.events) == 1


async def test_a_memory_correction_carries_only_the_kind(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    """EVT-030: the correction event needs a correlation id and carries no text."""
    jobs = make_analytics_jobs()

    uncorrelated = telemetry_event(
        "memory_corrected", {"kind": "preference"}, event_id="correction-0"
    )
    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(uncorrelated))

    with_text = telemetry_event(
        "memory_corrected",
        {"kind": "preference", "content": "I prefer morning meetings."},
        event_id="correction-1",
        correlation_id="correlation-9",
    )
    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(with_text))

    corrected = telemetry_event(
        "memory_corrected",
        {"kind": "preference"},
        event_id="correction-2",
        correlation_id="correlation-9",
    )
    await jobs.handle_ingest(analytics_envelope(corrected))

    assert len(warehouse.events) == 1
    assert warehouse.events[0].name is EventName.MEMORY_CORRECTED
    assert warehouse.events[0].payload == {"kind": "preference"}


# -- Consent gating and suppressed surfaces ----------------------------------


async def test_events_are_absent_before_consent(
    make_analytics_jobs, warehouse: FakeWarehouse, caplog
) -> None:
    jobs = make_analytics_jobs()
    caplog.set_level(logging.INFO, logger="workers.analytics")

    await jobs.handle_ingest(analytics_envelope(telemetry_event(), consent=False))

    assert warehouse.events == []
    assert "suppressed" in caplog.text


@pytest.mark.parametrize("surface", ["age_gate", "invite"])
async def test_age_gate_and_invite_events_never_fire(
    make_analytics_jobs, warehouse: FakeWarehouse, surface: str
) -> None:
    jobs = make_analytics_jobs()

    await jobs.handle_ingest(
        analytics_envelope(telemetry_event(), surface=surface)
    )

    assert warehouse.events == []


# -- Sampling -----------------------------------------------------------------


async def test_high_volume_delivery_events_are_sampled(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    dropped = make_analytics_jobs(sample_decision=lambda event: False)
    sent = make_analytics_jobs(sample_decision=lambda event: True)
    event = telemetry_event(
        "shadow_message_sent", {"kind": "shadow_shadow"}, event_id="delivery-1"
    )

    await dropped.handle_ingest(analytics_envelope(event))
    assert warehouse.events == []

    await sent.handle_ingest(analytics_envelope(event, job_id="job-2"))
    assert len(warehouse.events) == 1


async def test_funnel_events_are_never_sampled(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs(sample_decision=lambda event: False)

    await jobs.handle_ingest(
        analytics_envelope(
            telemetry_event(
                "thread_resolved",
                {"kind": "owner_shadow"},
                event_id="funnel-1",
            )
        )
    )

    assert len(warehouse.events) == 1


# -- Warehouse failures and idempotency --------------------------------------


async def test_a_warehouse_failure_is_retryable_then_succeeds(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    envelope = analytics_envelope(telemetry_event())
    warehouse.error = WarehouseUnavailable("warehouse is down")

    with pytest.raises(RetryableJobError):
        await jobs.handle_ingest(envelope)
    assert warehouse.events == []

    warehouse.error = None
    await jobs.handle_ingest(envelope)
    assert len(warehouse.events) == 1


async def test_a_warehouse_rejection_is_terminal(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    warehouse.error = WarehouseRejected("bad event")

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(telemetry_event()))
    assert warehouse.events == []


async def test_a_duplicate_event_is_written_once(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    jobs = make_analytics_jobs()
    envelope = analytics_envelope(telemetry_event())

    await jobs.handle_ingest(envelope)
    await jobs.handle_ingest(envelope)

    assert len(warehouse.events) == 1


async def test_an_unconfigured_warehouse_is_terminal(fake_redis) -> None:
    from workers.idempotency import EffectKeyGuard
    from workers.jobs.analytics import AnalyticsJobSettings

    jobs = AnalyticsJobs(
        settings=AnalyticsJobSettings(),
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
    )

    with pytest.raises(TerminalJobError):
        await jobs.handle_ingest(analytics_envelope(telemetry_event()))


# -- HTTP warehouse boundary --------------------------------------------------


def _sink(status_code: int) -> HttpWarehouseSink:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(status_code, json={"accepted": True})
    )
    return HttpWarehouseSink(
        "https://warehouse.invalid",
        timeout_seconds=1.0,
        transport=transport,
    )


async def test_the_http_sink_accepts_a_2xx() -> None:
    event = TelemetryEvent.model_validate(telemetry_event())
    await _sink(202).write(event)


@pytest.mark.parametrize("status_code", [500, 503])
async def test_the_http_sink_classifies_a_server_error_as_retryable(
    status_code: int,
) -> None:
    event = TelemetryEvent.model_validate(telemetry_event())
    with pytest.raises(WarehouseUnavailable):
        await _sink(status_code).write(event)


@pytest.mark.parametrize("status_code", [408, 425, 429])
async def test_the_http_sink_classifies_a_throttle_as_retryable(
    status_code: int,
) -> None:
    event = TelemetryEvent.model_validate(telemetry_event())
    with pytest.raises(WarehouseUnavailable):
        await _sink(status_code).write(event)


@pytest.mark.parametrize("status_code", [400, 422])
async def test_the_http_sink_classifies_a_client_error_as_terminal(
    status_code: int,
) -> None:
    event = TelemetryEvent.model_validate(telemetry_event())
    with pytest.raises(WarehouseRejected):
        await _sink(status_code).write(event)


# -- Schema parity ------------------------------------------------------------


def test_event_models_match_the_canonical_schema() -> None:
    """The worker models cannot drift from packages/core telemetry/schema.json."""
    root = Path(__file__).resolve().parents[4]
    schema = json.loads(
        (root / "packages" / "core" / "src" / "telemetry" / "schema.json").read_text(
            encoding="utf-8"
        )
    )

    assert set(schema["properties"]["name"]["enum"]) == {
        member.value for member in EventName
    }
    envelope_fields = TelemetryEvent.model_fields
    required_envelope = {
        name for name, field in envelope_fields.items() if field.is_required()
    }
    assert set(schema["required"]) == required_envelope
    assert set(schema["properties"]) == set(envelope_fields)

    definitions = schema["$defs"]
    for member in EventName:
        definition = definitions[member.value]
        model = PAYLOAD_MODELS[member]
        fields = model.model_fields
        aliases = {field.alias or name for name, field in fields.items()}
        required = {
            field.alias or name
            for name, field in fields.items()
            if field.is_required()
        }
        assert definition.get("additionalProperties") is False
        assert aliases == set(definition["properties"])
        assert required == set(definition["required"])


# -- Client and worker catalog parity (EVT-033..EVT-044) ----------------------


NEW_CLIENT_EVENTS = [
    ("data_copy_requested", {}, {}),
    ("account_deletion_requested", {}, {}),
    ("thread_paused", {"cause": "owner"}, {"cause": "owner"}),
    ("thread_resumed", {"cause": "safety"}, {"cause": "safety"}),
    ("friendship_revoked", {}, {}),
    (
        "voice_updated",
        {"scope": "friendship", "tone": "warm"},
        {"scope": "friendship", "tone": "warm"},
    ),
    ("intent_received", {}, {}),
    ("thread_proposal_shown", {"status": "proposed"}, {"status": "proposed"}),
    ("thread_proposal_confirmed", {"status": "confirmed"}, {"status": "confirmed"}),
    ("thread_proposal_cancelled", {"status": "cancelled"}, {"status": "cancelled"}),
    ("thread_spawned", {"kind": "shadow_shadow"}, {"kind": "shadow_shadow"}),
    ("thread_outcome_returned", {"status": "active"}, {"status": "active"}),
]


@pytest.mark.parametrize(
    ("name", "payload", "canonical"),
    NEW_CLIENT_EVENTS,
    ids=[row[0] for row in NEW_CLIENT_EVENTS],
)
async def test_a_new_catalog_event_reaches_the_warehouse(
    make_analytics_jobs,
    warehouse: FakeWarehouse,
    name: str,
    payload: dict[str, object],
    canonical: dict[str, object],
) -> None:
    jobs = make_analytics_jobs()

    await jobs.handle_ingest(analytics_envelope(telemetry_event(name, payload)))

    assert len(warehouse.events) == 1
    assert warehouse.events[0].name.value == name
    assert warehouse.events[0].payload == canonical


@pytest.mark.parametrize(
    ("name", "payload"),
    [
        ("data_copy_requested", {"cause": "owner"}),
        ("account_deletion_requested", {"scope": "shadow"}),
        ("thread_paused", {}),
        ("thread_resumed", {"cause": "owner", "tone": "warm"}),
        ("friendship_revoked", {"cause": "owner"}),
        ("voice_updated", {"scope": "friendship"}),
        ("intent_received", {"status": "proposed"}),
        ("thread_proposal_shown", {}),
        ("thread_proposal_confirmed", {"status": "confirmed", "kind": "shadow_shadow"}),
        ("thread_proposal_cancelled", {"kind": "shadow_shadow"}),
        ("thread_spawned", {"status": "active"}),
        ("thread_outcome_returned", {"kind": "owner_shadow"}),
    ],
)
async def test_a_new_catalog_event_rejects_a_drifted_payload(
    make_analytics_jobs, name: str, payload: dict[str, object]
) -> None:
    jobs = make_analytics_jobs()

    with pytest.raises(TerminalJobError, match="does not match"):
        await jobs.handle_ingest(analytics_envelope(telemetry_event(name, payload)))


# -- Provider vocabulary ------------------------------------------------------


async def test_a_stripe_connection_link_is_accepted(
    make_analytics_jobs, warehouse: FakeWarehouse
) -> None:
    """EVT-020 carries the provider the connector stored, Stripe included."""
    jobs = make_analytics_jobs()

    await jobs.handle_ingest(
        analytics_envelope(
            telemetry_event("connection_linked", {"provider": "stripe"})
        )
    )

    assert len(warehouse.events) == 1
    assert warehouse.events[0].name is EventName.CONNECTION_LINKED
    assert warehouse.events[0].payload == {"provider": "stripe"}
