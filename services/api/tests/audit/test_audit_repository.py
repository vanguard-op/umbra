"""Audit query construction (NFR-021).

The pure statement builder is executed against SQLite so filters, inclusive date
bounds, newest-first ordering, and keyset paging are proven on real SQL.
"""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from app.audit.repository import (
    AuditQueryError,
    build_list_statement,
    decode_cursor,
    encode_cursor,
)
from app.audit.schemas import AuditQuery
from app.persistence.models.audit import AuditEvent
from app.persistence.models.enums import ActorRole, AuditTargetType


def _event(
    event_id: str,
    *,
    created_at: datetime,
    actor_role: ActorRole = ActorRole.TRUST_SAFETY,
    action: str = "clear_report_hold",
    target_type: AuditTargetType = AuditTargetType.REPORT,
) -> AuditEvent:
    return AuditEvent(
        id=event_id,
        actor_id="reviewer-1",
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        target_id="target-1",
        reason="Benchmark reason.",
        created_at=created_at,
    )


def _seed(session: Session) -> None:
    session.add_all(
        [
            _event(
                "audit-1",
                created_at=datetime(2026, 12, 1, 9, 0, tzinfo=UTC),
                actor_role=ActorRole.SUPPORT,
                action="read_case",
                target_type=AuditTargetType.REPORT,
            ),
            _event(
                "audit-2",
                created_at=datetime(2026, 12, 2, 9, 0, tzinfo=UTC),
                actor_role=ActorRole.TRUST_SAFETY,
                action="clear_report_hold",
                target_type=AuditTargetType.REPORT,
            ),
            _event(
                "audit-3",
                created_at=datetime(2026, 12, 3, 9, 0, tzinfo=UTC),
                actor_role=ActorRole.TRUST_SAFETY,
                action="suspend_shadow",
                target_type=AuditTargetType.SHADOW,
            ),
        ]
    )
    session.commit()


def _ids(session: Session, query: AuditQuery) -> list[str]:
    statement = build_list_statement(query)
    return [row.id for row in session.scalars(statement).all()]


def test_query_returns_newest_first(sync_session: Session) -> None:
    _seed(sync_session)

    assert _ids(sync_session, AuditQuery()) == ["audit-3", "audit-2", "audit-1"]


def test_actor_role_filter(sync_session: Session) -> None:
    _seed(sync_session)

    assert _ids(sync_session, AuditQuery(actorRole=ActorRole.SUPPORT)) == ["audit-1"]


def test_action_filter(sync_session: Session) -> None:
    _seed(sync_session)

    assert _ids(sync_session, AuditQuery(action="clear_report_hold")) == ["audit-2"]


def test_target_type_filter(sync_session: Session) -> None:
    _seed(sync_session)

    assert _ids(sync_session, AuditQuery(targetType=AuditTargetType.SHADOW)) == ["audit-3"]


def test_date_range_is_inclusive(sync_session: Session) -> None:
    _seed(sync_session)
    query = AuditQuery.model_validate(
        {
            "from": "2026-12-02T09:00:00Z",
            "to": "2026-12-03T09:00:00Z",
        }
    )

    assert _ids(sync_session, query) == ["audit-3", "audit-2"]


def test_inverted_date_range_is_rejected(sync_session: Session) -> None:
    _seed(sync_session)
    query = AuditQuery.model_validate(
        {
            "from": "2026-12-03T09:00:00Z",
            "to": "2026-12-01T09:00:00Z",
        }
    )

    with pytest.raises(AuditQueryError):
        build_list_statement(query)


def test_cursor_continues_after_the_last_returned_row(sync_session: Session) -> None:
    _seed(sync_session)
    first_query = AuditQuery(limit=2)

    first_rows = sync_session.scalars(build_list_statement(first_query)).all()
    page = first_rows[: first_query.limit]
    assert [row.id for row in page] == ["audit-3", "audit-2"]

    cursor = encode_cursor(page[-1])
    second_rows = sync_session.scalars(
        build_list_statement(AuditQuery(limit=2, cursor=cursor))
    ).all()

    assert [row.id for row in second_rows] == ["audit-1"]


def test_cursor_round_trips_its_position() -> None:
    event = _event("audit-9", created_at=datetime(2026, 12, 4, 9, 0, tzinfo=UTC))

    cursor = decode_cursor(encode_cursor(event))

    assert cursor.event_id == "audit-9"
    assert cursor.created_at == event.created_at


@pytest.mark.parametrize(
    "cursor",
    [
        "not-a-cursor",
        base64.urlsafe_b64encode(b"[]").decode("ascii"),
        base64.urlsafe_b64encode(json.dumps({"createdAt": "nope", "id": "x"}).encode()).decode(
            "ascii"
        ),
        base64.urlsafe_b64encode(
            json.dumps({"createdAt": "2026-12-04T09:00:00", "id": ""}).encode()
        ).decode("ascii"),
    ],
)
def test_an_unreadable_cursor_is_rejected(cursor: str) -> None:
    with pytest.raises(AuditQueryError):
        decode_cursor(cursor)


@pytest.mark.parametrize("limit", [0, 101])
def test_limit_is_bounded(limit: int) -> None:
    with pytest.raises(ValueError):
        AuditQuery(limit=limit)
