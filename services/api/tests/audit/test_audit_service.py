"""Audit write path behavior (NFR-021, FEAT-011 AC5).

The service owns validation and the append call but never commits. The unit of
work rolls back the whole privileged transaction when the audit write fails, so
the action cannot succeed without its entry.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.audit.schemas import AuditEntry, AuditQuery
from app.audit.service import (
    ACTION_CLEAR_REPORT_HOLD,
    ACTION_SUSPEND_SHADOW,
    ACTION_SUSPEND_USER,
    AuditActionError,
    query_events,
    record,
    record_hold_clearance,
    record_suspension,
)
from app.persistence.models.audit import AuditEvent
from app.persistence.models.enums import ActorRole, AuditTargetType
from app.persistence.unit_of_work import UnitOfWork


def _entry(**overrides: Any) -> AuditEntry:
    values: dict[str, Any] = {
        "actor_id": "reviewer-1",
        "actor_role": ActorRole.TRUST_SAFETY,
        "action": "clear_report_hold",
        "target_type": AuditTargetType.REPORT,
        "target_id": "report-1",
        "reason": "The message was a false positive.",
    }
    values.update(overrides)
    return AuditEntry(**values)


class _RecordingSession:
    """Minimal async session double that records adds and flushes."""

    def __init__(self, *, fail_flush: bool = False) -> None:
        self.added: list[Any] = []
        self.flushes = 0
        self.fail_flush = fail_flush
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        self.flushes += 1
        if self.fail_flush:
            raise OperationalError("INSERT INTO audit_events", {}, RuntimeError("store down"))

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True

    async def close(self) -> None:
        self.closed = True


class _Rows:
    def __init__(self, rows: list[AuditEvent]) -> None:
        self._rows = rows

    def scalars(self) -> _Rows:
        return self

    def all(self) -> list[AuditEvent]:
        return self._rows


class _QuerySession:
    def __init__(self, rows: list[AuditEvent]) -> None:
        self._rows = rows
        self.statement: Any = None

    async def execute(self, statement: Any) -> _Rows:
        self.statement = statement
        return _Rows(self._rows)


def _event(event_id: str, created_at: datetime) -> AuditEvent:
    return AuditEvent(
        id=event_id,
        actor_id="reviewer-1",
        actor_role=ActorRole.TRUST_SAFETY,
        action="clear_report_hold",
        target_type=AuditTargetType.REPORT,
        target_id="report-1",
        reason="Benchmark reason.",
        created_at=created_at,
    )


async def test_record_appends_every_required_field_and_flushes() -> None:
    session = _RecordingSession()

    result = await record(session, _entry())

    assert session.flushes == 1
    assert session.committed is False
    event = session.added[0]
    assert isinstance(event, AuditEvent)
    assert result.actorId == "reviewer-1"
    assert result.actorRole is ActorRole.TRUST_SAFETY
    assert result.action == "clear_report_hold"
    assert result.targetType is AuditTargetType.REPORT
    assert result.targetId == "report-1"
    assert result.reason == "The message was a false positive."
    assert result.createdAt.tzinfo is not None
    assert set(result.model_dump()) == {
        "id",
        "actorId",
        "actorRole",
        "action",
        "targetType",
        "targetId",
        "reason",
        "createdAt",
    }


async def test_failed_audit_write_rolls_back_the_privileged_action() -> None:
    session = _RecordingSession(fail_flush=True)
    unit_of_work = UnitOfWork(lambda: session)  # type: ignore[arg-type]
    privileged_action_change = object()

    with pytest.raises(OperationalError):
        async with unit_of_work:
            # The privileged action writes its own state first, then its entry.
            session.add(privileged_action_change)
            await record(unit_of_work.session, _entry())

    assert session.rolled_back is True
    assert session.committed is False
    assert session.closed is True
    assert session.added[0] is privileged_action_change


async def test_hold_clearance_writes_the_named_action_before_send() -> None:
    session = _RecordingSession()

    result = await record_hold_clearance(
        session,
        actor_id="reviewer-1",
        actor_role=ActorRole.TRUST_SAFETY,
        target_id="report-1",
        reason="False positive on a news discussion.",
    )

    assert result.action == ACTION_CLEAR_REPORT_HOLD
    assert result.targetType is AuditTargetType.REPORT
    assert result.reason == "False positive on a news discussion."
    assert session.flushes == 1


@pytest.mark.parametrize(
    ("target_type", "action"),
    [
        (AuditTargetType.SHADOW, ACTION_SUSPEND_SHADOW),
        (AuditTargetType.USER, ACTION_SUSPEND_USER),
    ],
)
async def test_suspension_writes_its_named_action(
    target_type: AuditTargetType,
    action: str,
) -> None:
    session = _RecordingSession()

    result = await record_suspension(
        session,
        actor_id="analyst-1",
        actor_role=ActorRole.TRUST_SAFETY,
        target_type=target_type,
        target_id="target-1",
        reason="Repeated harassment after a warning.",
    )

    assert result.action == action
    assert result.targetType is target_type
    assert result.actorRole is ActorRole.TRUST_SAFETY


async def test_suspension_rejects_a_non_suspension_target() -> None:
    session = _RecordingSession()

    with pytest.raises(AuditActionError):
        await record_suspension(
            session,
            actor_id="analyst-1",
            actor_role=ActorRole.TRUST_SAFETY,
            target_type=AuditTargetType.REPORT,
            target_id="report-1",
            reason="Wrong target class.",
        )

    assert session.added == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"actor_id": ""},
        {"actor_id": "   "},
        {"action": ""},
        {"target_id": ""},
        {"reason": ""},
        {"reason": "   "},
        {"reason": "x" * 501},
        {"action": "x" * 121},
        {"actor_role": "owner"},
        {"target_type": "connection"},
    ],
)
def test_an_entry_without_a_required_value_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        _entry(**overrides)


@pytest.mark.parametrize(
    "field",
    ["actor_id", "actor_role", "action", "target_type", "target_id", "reason"],
)
def test_every_required_field_must_be_present(field: str) -> None:
    values = _entry().model_dump()
    values.pop(field)

    with pytest.raises(ValidationError):
        AuditEntry(**values)


def test_reason_is_stored_without_surrounding_whitespace() -> None:
    entry = _entry(reason="  Reviewer cleared the hold.  ")

    assert entry.reason == "Reviewer cleared the hold."


async def test_query_returns_a_page_and_a_next_cursor() -> None:
    rows = [
        _event("audit-3", datetime(2026, 12, 5, 12, 0, tzinfo=UTC)),
        _event("audit-2", datetime(2026, 12, 5, 11, 0, tzinfo=UTC)),
        _event("audit-1", datetime(2026, 12, 5, 10, 0, tzinfo=UTC)),
    ]
    session = _QuerySession(rows)

    page = await query_events(session, AuditQuery(limit=2))

    assert [item.id for item in page.items] == ["audit-3", "audit-2"]
    assert page.nextCursor is not None


async def test_query_returns_a_null_cursor_on_the_last_page() -> None:
    session = _QuerySession([_event("audit-1", datetime(2026, 12, 5, 10, 0, tzinfo=UTC))])

    page = await query_events(session, AuditQuery(limit=2))

    assert [item.id for item in page.items] == ["audit-1"]
    assert page.nextCursor is None
