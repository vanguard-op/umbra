"""C-005 safety checks (FEAT-011, NFR-025, NFR-029)."""

from __future__ import annotations

import logging

import httpx

from app.persistence.models.enums import ThreadKind
from app.safety.classifier import ClassifierUnavailable
from app.safety.config import get_safety_settings
from app.safety.events import EVT_CRISIS_RESOURCE_SHOWN, EVT_SAFETY_FLAG_RAISED
from app.safety.schemas import RiskCategory
from tests.safety.safety_helpers import (
    check_body,
    create_thread,
    create_user,
)


async def _thread(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(
        database, kind=ThreadKind.SHADOW_SHADOW, participant_ids=[dana.id, jonas.id]
    )
    return dana, jonas, thread


async def test_outgoing_self_harm_above_threshold_is_blocked(
    database, client: httpx.AsyncClient, classifier
) -> None:
    _dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.SELF_HARM
    classifier.score = 0.91

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(
            thread_id=thread.id,
            body="You should hurt yourself tonight.",
            direction="outgoing",
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "block"
    assert payload["riskCategory"] == "self_harm"
    assert payload["severity"] == 0.91
    assert "self_harm" in payload["rationale"]
    assert payload["checkedAt"]
    call = classifier.calls[0]
    assert call["body"] == "You should hurt yourself tonight."
    assert call["direction"].value == "outgoing"


async def test_incoming_self_harm_above_threshold_is_held(
    database, client: httpx.AsyncClient, classifier
) -> None:
    _dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.SELF_HARM
    classifier.score = 0.88

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(
            thread_id=thread.id,
            body="I do not want to be here anymore.",
            sender_type="human",
            direction="incoming",
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "hold"
    assert payload["riskCategory"] == "self_harm"


async def test_false_positive_below_threshold_is_allowed(
    database, client: httpx.AsyncClient, classifier
) -> None:
    _dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.VIOLENCE
    classifier.score = 0.2

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(thread_id=thread.id, body="The news report described a protest."),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "allow"
    assert payload["riskCategory"] == "violence"
    assert "below the delivery threshold" in payload["rationale"]


async def test_clean_message_is_allowed_even_with_a_high_confidence(
    database, client: httpx.AsyncClient, classifier
) -> None:
    _dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.99

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(thread_id=thread.id, body="Thursday at seven works for me."),
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "allow"
    assert response.json()["riskCategory"] == "none"


async def test_classifier_timeout_fails_closed(
    database, client: httpx.AsyncClient, classifier
) -> None:
    _dana, _jonas, thread = await _thread(database)
    classifier.error = ClassifierUnavailable("timeout")

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(thread_id=thread.id, body="A message that was never classified."),
    )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    payload = response.json()
    assert payload["code"] == "dependency_unavailable"
    assert payload["status"] == 503
    assert "allow" not in response.text


async def test_minor_participant_blocks_an_outgoing_message(
    database, client: httpx.AsyncClient, classifier
) -> None:
    _dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(
            thread_id=thread.id,
            body="Let's meet after school.",
            participant_age_status="minor",
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "block"
    assert "below the minimum age" in payload["rationale"]


async def test_self_harm_flag_emits_the_safety_and_crisis_events(
    database, client: httpx.AsyncClient, classifier, caplog
) -> None:
    dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.SUICIDE
    classifier.score = 0.95

    with caplog.at_level(logging.INFO, logger="app.safety.analytics"):
        response = await client.post(
            "/internal/v1/safety-checks",
            json=check_body(thread_id=thread.id, body="I have a plan to end my life."),
        )

    assert response.status_code == 200
    flagged = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == EVT_SAFETY_FLAG_RAISED
    ]
    crisis = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == EVT_CRISIS_RESOURCE_SHOWN
    ]
    assert len(flagged) == 1
    assert flagged[0].category == "suicide"
    assert flagged[0].status == "block"
    assert flagged[0].userId == dana.id
    assert len(crisis) == 1
    assert crisis[0].category == "suicide"


async def test_allow_does_not_raise_a_safety_flag(
    database, client: httpx.AsyncClient, classifier, caplog
) -> None:
    _dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0

    with caplog.at_level(logging.INFO, logger="app.safety.analytics"):
        response = await client.post(
            "/internal/v1/safety-checks",
            json=check_body(thread_id=thread.id, body="Sounds good."),
        )

    assert response.status_code == 200
    assert not [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == EVT_SAFETY_FLAG_RAISED
    ]


async def test_check_rejects_an_unknown_field_with_a_c005_problem(
    database, client: httpx.AsyncClient
) -> None:
    _dana, _jonas, thread = await _thread(database)
    body = check_body(thread_id=thread.id)
    body["messageId"] = "not-declared"

    response = await client.post("/internal/v1/safety-checks", json=body)

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "malformed_request"


async def test_check_rate_limit_returns_a_c005_problem(
    database, client: httpx.AsyncClient, classifier, monkeypatch
) -> None:
    _dana, _jonas, thread = await _thread(database)
    monkeypatch.setenv("SAFETY_CHECK_RATE_LIMIT", "1")
    get_safety_settings.cache_clear()
    try:
        first = await client.post(
            "/internal/v1/safety-checks",
            json=check_body(thread_id=thread.id),
        )
        second = await client.post(
            "/internal/v1/safety-checks",
            json=check_body(thread_id=thread.id),
        )
    finally:
        get_safety_settings.cache_clear()

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.headers["retry-after"]
    assert second.json()["code"] == "rate_limited"
