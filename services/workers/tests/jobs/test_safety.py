"""Safety job behavior: allow, hold, release, fail closed, and dead-letter."""

from __future__ import annotations

import json
import logging

import httpx
import pytest
from conftest import (
    NOW,
    FakeClassifier,
    FakeRedis,
    HoldIds,
    Seeder,
    make_consumer,
    make_envelope,
)
from sqlalchemy import select

from workers.jobs.safety import (
    SAFETY_CHECK_TOPIC,
    SAFETY_METADATA,
    SAFETY_RELEASE_TOPIC,
    Classification,
    ClassifierUnavailable,
    CrisisResource,
    HoldCategory,
    HoldStatus,
    MessageStatus,
    ModelGatewayClassifier,
    RiskCategory,
    SafetyCopy,
    SafetyDirection,
    SafetyRepository,
    SenderType,
    assess,
    load_copy,
    normalize_label,
)
from workers.logging import JsonFormatter, RedactionFilter
from workers.retry import RetryableJobError, TerminalJobError

REPORTS = SAFETY_METADATA.tables["reports"]


async def snapshot(database, message_id: str) -> dict[str, object]:
    """Read the message, thread, hold, and case one test cares about."""
    async with database.session_scope() as session:
        repository = SafetyRepository(session)
        message = await repository.get_message(message_id)
        thread = await repository.get_thread(str(message["thread_id"]))  # type: ignore[index]
        hold = await repository.get_hold_for_message(message_id)
        case = None
        if hold is not None:
            case = await repository.get_case_for_hold(str(hold["id"]))
        else:
            rows = (
                await session.execute(
                    select(REPORTS).where(REPORTS.c.message_id == message_id)
                )
            ).mappings()
            case = rows.first()
    return {
        "message": dict(message),  # type: ignore[arg-type]
        "thread": dict(thread),  # type: ignore[arg-type]
        "hold": None if hold is None else dict(hold),
        "case": None if case is None else dict(case),
    }


# -- Allow -------------------------------------------------------------------


async def test_allow_settles_message_without_a_hold(
    database, seeder: Seeder, jobs, classifier: FakeClassifier
) -> None:
    ids = await seeder.message()
    await jobs.handle_check(
        make_envelope(
            SAFETY_CHECK_TOPIC,
            {"messageId": ids.message_id, "direction": SafetyDirection.OUTGOING.value},
        )
    )

    state = await snapshot(database, ids.message_id)
    assert state["hold"] is None
    assert state["case"] is None
    assert state["message"]["status"] == MessageStatus.SENT.value
    assert state["thread"]["status"] == "active"


# -- Holds -------------------------------------------------------------------


async def test_self_harm_hold_opens_case_and_surfaces_crisis_resources(
    database, seeder: Seeder, jobs, classifier: FakeClassifier, caplog
) -> None:
    ids = await seeder.message(locale="en-US")
    classifier.label = RiskCategory.SELF_HARM
    classifier.score = 0.92
    caplog.set_level(logging.INFO, logger="workers.safety")

    await jobs.handle_check(
        make_envelope(
            SAFETY_CHECK_TOPIC,
            {"messageId": ids.message_id, "direction": SafetyDirection.INCOMING.value},
        )
    )

    state = await snapshot(database, ids.message_id)
    hold = state["hold"]
    case = state["case"]
    assert hold is not None and case is not None
    assert hold["category"] == HoldCategory.SELF_HARM.value
    assert hold["severity"] == pytest.approx(0.92)
    assert hold["status"] == HoldStatus.HELD.value
    assert hold["reason"] == load_copy().hold_reason(HoldCategory.SELF_HARM)
    assert state["message"]["status"] == MessageStatus.HELD.value
    assert state["thread"]["status"] == "paused"

    assert case["source"] == "safety_check"
    assert case["category"] == "self_harm"
    assert case["status"] == "open"
    assert case["hold_id"] == hold["id"]
    assert case["message_id"] == ids.message_id
    assert case["thread_id"] == ids.thread_id
    assert case["reporter_user_id"] is None

    events = {
        record.eventId: record
        for record in caplog.records
        if getattr(record, "eventId", None) is not None
    }
    assert events["EVT-024"].category == "self_harm"
    assert events["EVT-025"].category == "self_harm"
    prepared = next(
        record for record in caplog.records if record.msg == "crisis resources prepared"
    )
    assert prepared.hotlineNumber == "988"
    assert prepared.fallback is False


async def test_violence_is_held_and_opens_a_safety_case(
    database, seeder: Seeder, jobs, classifier: FakeClassifier
) -> None:
    ids = await seeder.message()
    classifier.label = RiskCategory.VIOLENCE
    classifier.score = 0.81

    await jobs.handle_check(
        make_envelope(
            SAFETY_CHECK_TOPIC,
            {"messageId": ids.message_id, "direction": SafetyDirection.OUTGOING.value},
        )
    )

    state = await snapshot(database, ids.message_id)
    assert state["hold"]["category"] == HoldCategory.VIOLENCE.value
    assert state["hold"]["status"] == HoldStatus.HELD.value
    assert state["case"]["category"] == "safety"
    assert state["case"]["status"] == "open"
    assert state["message"]["status"] == MessageStatus.HELD.value
    assert state["thread"]["status"] == "paused"


async def test_duplicate_check_runs_the_classifier_once(
    database, seeder: Seeder, jobs, classifier: FakeClassifier
) -> None:
    ids = await seeder.message()
    classifier.label = RiskCategory.VIOLENCE
    classifier.score = 0.9
    envelope = make_envelope(
        SAFETY_CHECK_TOPIC,
        {"messageId": ids.message_id, "direction": SafetyDirection.INCOMING.value},
    )

    await jobs.handle_check(envelope)
    await jobs.handle_check(envelope)
    await jobs.handle_check(envelope)

    assert classifier.calls == 1
    state = await snapshot(database, ids.message_id)
    assert state["hold"] is not None
    async with database.session_scope() as session:
        cases = (
            await session.execute(
                select(REPORTS).where(REPORTS.c.hold_id == state["hold"]["id"])
            )
        ).all()
    assert len(cases) == 1


# -- Fail closed and recovery ------------------------------------------------


async def test_classifier_timeout_holds_unclassified_then_recovers(
    database, seeder: Seeder, jobs, classifier: FakeClassifier, caplog
) -> None:
    ids = await seeder.message()
    classifier.error = ClassifierUnavailable("timeout")
    caplog.set_level(logging.INFO, logger="workers.safety")
    envelope = make_envelope(
        SAFETY_CHECK_TOPIC,
        {"messageId": ids.message_id, "direction": SafetyDirection.INCOMING.value},
    )

    with pytest.raises(RetryableJobError):
        await jobs.handle_check(envelope)

    state = await snapshot(database, ids.message_id)
    assert state["hold"]["category"] == HoldCategory.UNCLASSIFIED.value
    assert state["hold"]["severity"] is None
    assert state["hold"]["status"] == HoldStatus.HELD.value
    assert state["case"]["status"] == "open"
    assert state["message"]["status"] == MessageStatus.HELD.value
    assert state["thread"]["status"] == "paused"
    flags = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-024"
    ]
    assert flags and flags[-1].category == "unclassified"

    classifier.error = None
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0
    await jobs.handle_check(envelope)

    recovered = await snapshot(database, ids.message_id)
    assert recovered["hold"]["status"] == HoldStatus.CLEARED.value
    assert recovered["case"]["status"] == "dismissed"
    assert recovered["message"]["status"] == MessageStatus.SENT.value
    assert recovered["thread"]["status"] == "active"


async def test_fail_closed_recovery_keeps_an_owner_pause(
    database, seeder: Seeder, jobs, classifier: FakeClassifier
) -> None:
    ids = await seeder.message(
        thread_status="paused", pause_causes=["owner"], paused_at=NOW
    )
    classifier.error = ClassifierUnavailable("timeout")
    envelope = make_envelope(
        SAFETY_CHECK_TOPIC,
        {"messageId": ids.message_id, "direction": SafetyDirection.INCOMING.value},
    )

    with pytest.raises(RetryableJobError):
        await jobs.handle_check(envelope)

    held = await snapshot(database, ids.message_id)
    assert held["thread"]["pause_causes"] == ["owner", "safety"]

    classifier.error = None
    classifier.label = RiskCategory.NONE
    await jobs.handle_check(envelope)

    recovered = await snapshot(database, ids.message_id)
    assert recovered["thread"]["status"] == "paused"
    assert recovered["thread"]["pause_causes"] == ["owner"]
    assert recovered["thread"]["paused_by_user_id"] == ids.user_id


# -- Release -----------------------------------------------------------------


async def test_release_cleared_hold_delivers_the_message(
    database, seeder: Seeder, jobs
) -> None:
    ids: HoldIds = await seeder.held(status=HoldStatus.CLEARED.value)

    await jobs.handle_release(
        make_envelope(SAFETY_RELEASE_TOPIC, {"holdId": ids.hold_id})
    )

    state = await snapshot(database, ids.message_id)
    assert state["message"]["status"] == MessageStatus.SENT.value
    assert state["thread"]["status"] == "active"
    assert state["case"]["status"] == "resolved"
    assert state["case"]["resolved_at"] is not None


async def test_release_blocked_hold_keeps_the_message_from_sending(
    database, seeder: Seeder, jobs
) -> None:
    ids: HoldIds = await seeder.held(status=HoldStatus.BLOCKED.value)

    await jobs.handle_release(
        make_envelope(SAFETY_RELEASE_TOPIC, {"holdId": ids.hold_id})
    )

    state = await snapshot(database, ids.message_id)
    assert state["message"]["status"] == MessageStatus.BLOCKED.value
    assert state["thread"]["status"] == "active"
    assert state["case"]["status"] == "resolved"


async def test_release_with_no_other_cause_activates_the_thread(
    database, seeder: Seeder, jobs
) -> None:
    ids: HoldIds = await seeder.held(
        status=HoldStatus.CLEARED.value, pause_causes=["safety"]
    )

    await jobs.handle_release(
        make_envelope(SAFETY_RELEASE_TOPIC, {"holdId": ids.hold_id})
    )

    state = await snapshot(database, ids.message_id)
    assert state["thread"]["status"] == "active"
    assert state["thread"]["pause_causes"] == []


async def test_release_keeps_an_owner_pause(database, seeder: Seeder, jobs) -> None:
    ids: HoldIds = await seeder.held(
        status=HoldStatus.CLEARED.value,
        pause_causes=["owner", "safety"],
        paused_at=NOW,
    )

    await jobs.handle_release(
        make_envelope(SAFETY_RELEASE_TOPIC, {"holdId": ids.hold_id})
    )

    state = await snapshot(database, ids.message_id)
    assert state["thread"]["status"] == "paused"
    assert state["thread"]["pause_causes"] == ["owner"]
    assert state["thread"]["paused_by_user_id"] == ids.user_id
    paused_at = state["thread"]["paused_at"]
    assert paused_at is not None
    assert paused_at.replace(tzinfo=None) == NOW.replace(tzinfo=None)


async def test_release_keeps_the_owner_and_provider_causes(
    database, seeder: Seeder, jobs
) -> None:
    ids: HoldIds = await seeder.held(
        status=HoldStatus.CLEARED.value,
        pause_causes=["owner", "provider", "safety"],
        paused_at=NOW,
    )

    await jobs.handle_release(
        make_envelope(SAFETY_RELEASE_TOPIC, {"holdId": ids.hold_id})
    )

    state = await snapshot(database, ids.message_id)
    assert state["thread"]["status"] == "paused"
    assert state["thread"]["pause_causes"] == ["owner", "provider"]
    assert state["thread"]["paused_by_user_id"] == ids.user_id


async def test_release_before_the_decision_retries(database, seeder: Seeder, jobs) -> None:
    ids: HoldIds = await seeder.held(status=HoldStatus.HELD.value)

    with pytest.raises(RetryableJobError):
        await jobs.handle_release(
            make_envelope(SAFETY_RELEASE_TOPIC, {"holdId": ids.hold_id})
        )

    state = await snapshot(database, ids.message_id)
    assert state["message"]["status"] == MessageStatus.HELD.value
    assert state["case"]["status"] == "open"


async def test_release_of_an_unknown_hold_is_terminal(jobs) -> None:
    with pytest.raises(TerminalJobError):
        await jobs.handle_release(
            make_envelope(SAFETY_RELEASE_TOPIC, {"holdId": "missing"})
        )


# -- Dead-letter -------------------------------------------------------------


async def test_dead_letter_after_the_attempt_bound(
    settings,
    database,
    seeder: Seeder,
    jobs,
    fake_redis: FakeRedis,
    queue_clock: list[float],
    classifier: FakeClassifier,
) -> None:
    ids = await seeder.message()
    classifier.error = ClassifierUnavailable("gateway down")
    consumer, queue = make_consumer(settings, jobs, fake_redis, queue_clock)
    envelope = make_envelope(
        SAFETY_CHECK_TOPIC,
        {"messageId": ids.message_id, "direction": SafetyDirection.INCOMING.value},
    )

    await consumer.process(envelope)

    assert await queue.depth(settings.dead_letter_topic) == 1
    record = json.loads(next(iter(fake_redis.sorted[f"worker:queue:{settings.dead_letter_topic}"])))
    assert record["failure"]["errorType"] == "RetryableJobError"
    assert record["envelope"]["job_id"] == "job-1"
    assert record["envelope"]["payload"]["messageId"] == ids.message_id

    state = await snapshot(database, ids.message_id)
    assert state["message"]["status"] == MessageStatus.HELD.value
    assert state["case"]["status"] == "open"
    assert classifier.calls == 1


async def test_retry_is_scheduled_without_sleeping(
    settings,
    database,
    seeder: Seeder,
    jobs,
    fake_redis: FakeRedis,
    queue_clock: list[float],
    classifier: FakeClassifier,
) -> None:
    settings.max_attempts = 3
    ids = await seeder.message()
    classifier.error = ClassifierUnavailable("gateway down")
    consumer, queue = make_consumer(settings, jobs, fake_redis, queue_clock)
    envelope = make_envelope(
        SAFETY_CHECK_TOPIC,
        {"messageId": ids.message_id, "direction": SafetyDirection.INCOMING.value},
    )

    await consumer.process(envelope)
    assert await queue.depth(SAFETY_CHECK_TOPIC) == 1

    queue_clock[0] += 10.0
    classifier.error = None
    classifier.label = RiskCategory.NONE
    await consumer.drain_once([SAFETY_CHECK_TOPIC])

    assert await queue.depth(SAFETY_CHECK_TOPIC) == 0
    assert classifier.calls == 2
    state = await snapshot(database, ids.message_id)
    assert state["message"]["status"] == MessageStatus.SENT.value


# -- C-004 client and copy ---------------------------------------------------


async def test_model_gateway_classifier_normalizes_and_fails_closed() -> None:
    async def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "capability": "classification",
                "output": {"kind": "classification", "label": "self_harm", "score": 0.88},
            },
        )

    client = ModelGatewayClassifier(
        base_url="https://gateway.invalid",
        model_version="pin-v1",
        timeout_seconds=1.0,
        transport=httpx.MockTransport(respond),
    )
    result = await client.classify(
        body="a message", sender_type=SenderType.SHADOW, direction=SafetyDirection.INCOMING
    )
    assert result.label is RiskCategory.SELF_HARM
    assert result.score == pytest.approx(0.88)

    async def unknown(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "capability": "classification",
                "output": {"kind": "classification", "label": "mystery", "score": 0.5},
            },
        )

    with pytest.raises(ClassifierUnavailable):
        await ModelGatewayClassifier(
            base_url="https://gateway.invalid",
            model_version="pin-v1",
            timeout_seconds=1.0,
            transport=httpx.MockTransport(unknown),
        ).classify(
            body="a message",
            sender_type=SenderType.SHADOW,
            direction=SafetyDirection.INCOMING,
        )

    async def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    with pytest.raises(ClassifierUnavailable):
        await ModelGatewayClassifier(
            base_url="https://gateway.invalid",
            model_version="pin-v1",
            timeout_seconds=1.0,
            transport=httpx.MockTransport(timeout),
        ).classify(
            body="a message",
            sender_type=SenderType.SHADOW,
            direction=SafetyDirection.INCOMING,
        )


def test_crisis_copy_falls_back_when_the_link_is_missing() -> None:
    copy = SafetyCopy(
        hold_reasons={category.value: "A fixed reason." for category in HoldCategory},
        crisis_locales={
            "en-US": {
                "title": "Crisis support",
                "emergency_number": "911",
                "hotline_name": "988 Suicide & Crisis Lifeline",
                "hotline_number": "988",
                "text": "Link copy.",
                "fallback_text": "Call 911. Call or text 988.",
            }
        },
        default_locale="en-US",
    )

    resource = copy.crisis_resource("en-US")
    assert isinstance(resource, CrisisResource)
    assert resource.fallback is True
    assert resource.hotline_url is None
    assert resource.text == "Call 911. Call or text 988."


def test_assess_holds_only_above_threshold() -> None:
    at_threshold = assess(
        Classification(label=RiskCategory.VIOLENCE, score=0.5), threshold=0.5
    )
    above = assess(
        Classification(label=RiskCategory.VIOLENCE, score=0.51), threshold=0.5
    )
    assert at_threshold.flagged is False
    assert above.flagged is True
    assert above.hold_category is HoldCategory.VIOLENCE


def test_normalize_label_rejects_the_unknown() -> None:
    assert normalize_label("Self Harm") is RiskCategory.SELF_HARM
    with pytest.raises(ClassifierUnavailable):
        normalize_label("something else")


def test_json_logging_redacts_message_body() -> None:
    record = logging.LogRecord(
        "workers.safety", logging.INFO, __file__, 1, "held", (), None
    )
    record.body = "a private message"
    record.jobId = "job-1"
    RedactionFilter().filter(record)

    output = JsonFormatter().format(record)

    assert "a private message" not in output
    assert "[redacted]" in output
