"""The audit table is insert-only (NFR-021, FEAT-011 AC5).

These tests exercise the real ORM guards against SQLite: a normal update, a
delete, a merge, and the two bulk statements all fail before SQL reaches the
database, and the original row survives.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import delete, update
from sqlalchemy.orm import Session

from app.audit.models import AuditAppendOnlyError, AuditEvent
from app.persistence.models.enums import ActorRole, AuditTargetType


def _seed(session: Session, event_id: str = "audit-1") -> AuditEvent:
    event = AuditEvent(
        id=event_id,
        actor_id="reviewer-1",
        actor_role=ActorRole.TRUST_SAFETY,
        action="clear_report_hold",
        target_type=AuditTargetType.REPORT,
        target_id="report-1",
        reason="False positive on a news discussion.",
        created_at=datetime(2026, 12, 5, 9, 0, tzinfo=UTC),
    )
    session.add(event)
    session.commit()
    return event


def test_insert_appends_the_row(sync_session: Session) -> None:
    _seed(sync_session)

    assert sync_session.get(AuditEvent, "audit-1") is not None


def test_update_is_rejected_and_the_row_is_unchanged(sync_session: Session) -> None:
    _seed(sync_session)
    event = sync_session.get(AuditEvent, "audit-1")
    assert event is not None

    event.reason = "Rewritten after the fact."

    with pytest.raises(AuditAppendOnlyError):
        sync_session.commit()
    sync_session.rollback()

    stored = sync_session.get(AuditEvent, "audit-1")
    assert stored is not None
    assert stored.reason == "False positive on a news discussion."


def test_delete_is_rejected_and_the_row_survives(sync_session: Session) -> None:
    _seed(sync_session)
    event = sync_session.get(AuditEvent, "audit-1")
    assert event is not None

    sync_session.delete(event)

    with pytest.raises(AuditAppendOnlyError):
        sync_session.commit()
    sync_session.rollback()

    assert sync_session.get(AuditEvent, "audit-1") is not None


def test_merge_cannot_rewrite_a_row(sync_session: Session) -> None:
    _seed(sync_session)

    replacement = AuditEvent(
        id="audit-1",
        actor_id="reviewer-1",
        actor_role=ActorRole.TRUST_SAFETY,
        action="clear_report_hold",
        target_type=AuditTargetType.REPORT,
        target_id="report-1",
        reason="A different reason via merge.",
        created_at=datetime(2026, 12, 5, 9, 0, tzinfo=UTC),
    )
    sync_session.merge(replacement)

    with pytest.raises(AuditAppendOnlyError):
        sync_session.commit()
    sync_session.rollback()

    stored = sync_session.get(AuditEvent, "audit-1")
    assert stored is not None
    assert stored.reason == "False positive on a news discussion."


def test_bulk_update_is_rejected(sync_session: Session) -> None:
    _seed(sync_session)

    with pytest.raises(AuditAppendOnlyError):
        sync_session.execute(
            update(AuditEvent).values(reason="Rewritten in bulk.")
        )

    stored = sync_session.get(AuditEvent, "audit-1")
    assert stored is not None
    assert stored.reason == "False positive on a news discussion."


def test_bulk_delete_is_rejected(sync_session: Session) -> None:
    _seed(sync_session)

    with pytest.raises(AuditAppendOnlyError):
        sync_session.execute(delete(AuditEvent))

    assert sync_session.get(AuditEvent, "audit-1") is not None
