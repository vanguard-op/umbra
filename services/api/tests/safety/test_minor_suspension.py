"""A detected under-18 participant is suspended and escalated (FEAT-011).

The safety path keeps its fail-closed delivery decision and hands the confirmed
signal to the identity suspension operation. The account is suspended once, the
suspension and escalation land in the append-only audit log, and an audit store
failure leaves the account untouched while the check fails closed.
"""

from __future__ import annotations

import httpx
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.audit.models import AuditEvent
from app.identity.service import (
    MINOR_ESCALATION_ACTION,
    AccountSuspensionService,
)
from app.persistence.database import Database
from app.persistence.models.enums import ThreadKind, UserStatus
from app.persistence.models.identity import User
from app.safety.schemas import RiskCategory
from tests.safety.safety_helpers import check_body, create_thread, create_user


async def _thread(database: Database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(
        database, kind=ThreadKind.SHADOW_SHADOW, participant_ids=[dana.id, jonas.id]
    )
    return dana, jonas, thread


async def _status(database: Database, user_id: str) -> UserStatus | None:
    async with database.session() as session:
        user = await session.get(User, user_id)
        return None if user is None else user.status


async def _events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        rows = await session.scalars(select(AuditEvent).order_by(AuditEvent.created_at))
        return list(rows.all())


class FailingAudit:
    """An audit writer that reports the store as unavailable."""

    def __init__(self, session: object) -> None:
        self._session = session

    async def record_suspension(self, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store unavailable")

    async def record_escalation(self, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store unavailable")


async def test_an_outgoing_minor_is_suspended_and_escalated(
    database: Database, client: httpx.AsyncClient, classifier
) -> None:
    dana, jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(
            thread_id=thread.id,
            body="Let's meet after school.",
            direction="outgoing",
            participant_age_status="minor",
        ),
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "block"
    assert await _status(database, dana.id) is UserStatus.SUSPENDED
    assert await _status(database, jonas.id) is UserStatus.ACTIVE

    events = await _events(database)
    assert [item.action for item in events] == ["suspend_user", MINOR_ESCALATION_ACTION]
    assert all(item.actor_id == "system" and item.reason for item in events)
    escalation = events[1]
    assert escalation.target_id == thread.id


async def test_an_incoming_minor_suspends_the_recipient(
    database: Database, client: httpx.AsyncClient, classifier
) -> None:
    dana, jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(
            thread_id=thread.id,
            body="Are you old enough for this?",
            sender_type="human",
            direction="incoming",
            participant_age_status="minor",
        ),
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "hold"
    assert await _status(database, jonas.id) is UserStatus.SUSPENDED
    assert await _status(database, dana.id) is UserStatus.ACTIVE


async def test_a_repeated_detection_escalates_exactly_once(
    database: Database, client: httpx.AsyncClient, classifier
) -> None:
    dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0
    body = check_body(
        thread_id=thread.id,
        body="Let's meet after school.",
        direction="outgoing",
        participant_age_status="minor",
    )

    first = await client.post("/internal/v1/safety-checks", json=body)
    second = await client.post("/internal/v1/safety-checks", json=body)

    assert first.status_code == 200
    # A suspended participant is a closed contact, so the repeat check cannot
    # resolve the thread and fails closed without writing a second case.
    assert second.status_code == 503
    assert second.json()["code"] == "dependency_unavailable"
    assert await _status(database, dana.id) is UserStatus.SUSPENDED
    assert len(await _events(database)) == 2


async def test_an_audit_failure_keeps_the_account_and_holds_the_message(
    database: Database, client: httpx.AsyncClient, classifier, app
) -> None:
    dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0
    app.state.minor_suspensions = AccountSuspensionService(
        database=database, audit_factory=FailingAudit
    )

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(
            thread_id=thread.id,
            body="Let's meet after school.",
            direction="outgoing",
            participant_age_status="minor",
        ),
    )

    assert response.status_code == 503
    assert response.json()["code"] == "dependency_unavailable"
    assert await _status(database, dana.id) is UserStatus.ACTIVE
    assert await _events(database) == []


async def test_an_adult_participant_is_not_suspended(
    database: Database, client: httpx.AsyncClient, classifier
) -> None:
    dana, _jonas, thread = await _thread(database)
    classifier.label = RiskCategory.NONE
    classifier.score = 0.0

    response = await client.post(
        "/internal/v1/safety-checks",
        json=check_body(
            thread_id=thread.id,
            body="Let's meet after school.",
            direction="outgoing",
            participant_age_status="adult",
        ),
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "allow"
    assert await _status(database, dana.id) is UserStatus.ACTIVE
    assert await _events(database) == []
