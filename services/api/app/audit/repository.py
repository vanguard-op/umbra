"""Async SQLAlchemy access for the append-only audit table (NFR-021).

This repository is the only code that reads or writes ``audit_events``. It
exposes an insert and a filtered newest-first read; there is deliberately no
update, delete, or merge helper. Paging uses a keyset cursor so an entry that
arrives between pages never shifts the result set.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit.models import AuditEvent
from app.audit.schemas import AuditQuery


class AuditQueryError(ValueError):
    """Raised when a caller supplies an unreadable audit cursor or date range."""


@dataclass(frozen=True)
class AuditCursor:
    """Decoded keyset position: creation time plus the row identifier."""

    created_at: datetime
    event_id: str


def encode_cursor(event: AuditEvent) -> str:
    payload = json.dumps(
        {"createdAt": event.created_at.isoformat(), "id": event.id},
        separators=(",", ":"),
    )
    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")


def decode_cursor(cursor: str) -> AuditCursor:
    """Decode an opaque cursor, rejecting anything this module did not emit."""
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        payload = json.loads(raw)
        created_at = datetime.fromisoformat(payload["createdAt"])
        event_id = payload["id"]
    except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
        raise AuditQueryError("The audit cursor is not readable.") from exc
    if not isinstance(event_id, str) or not event_id:
        raise AuditQueryError("The audit cursor is not readable.")
    return AuditCursor(created_at=created_at, event_id=event_id)


def _filter_conditions(query: AuditQuery) -> list[object]:
    """Build the filters shared by the paged read and the export read."""
    conditions: list[object] = []

    if query.actor_role is not None:
        conditions.append(AuditEvent.actor_role == query.actor_role)
    if query.action is not None:
        conditions.append(AuditEvent.action == query.action)
    if query.target_type is not None:
        conditions.append(AuditEvent.target_type == query.target_type)
    if query.created_from is not None:
        conditions.append(AuditEvent.created_at >= query.created_from)
    if query.created_to is not None:
        conditions.append(AuditEvent.created_at <= query.created_to)
    if query.created_from is not None and query.created_to is not None:
        if query.created_from > query.created_to:
            raise AuditQueryError("The audit date range is inverted.")
    return conditions


def build_list_statement(query: AuditQuery) -> Select[tuple[AuditEvent]]:
    """Build the newest-first filtered select, fetching one row past the page."""
    conditions = _filter_conditions(query)
    if query.cursor is not None:
        cursor = decode_cursor(query.cursor)
        conditions.append(
            or_(
                AuditEvent.created_at < cursor.created_at,
                and_(
                    AuditEvent.created_at == cursor.created_at,
                    AuditEvent.id < cursor.event_id,
                ),
            )
        )

    statement = select(AuditEvent)
    if conditions:
        statement = statement.where(*conditions)
    return statement.order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc()).limit(
        query.limit + 1
    )


def build_export_statement(
    query: AuditQuery, *, limit: int
) -> Select[tuple[AuditEvent]]:
    """Build the newest-first export select for the same filters.

    The export has no cursor: it returns the whole filtered range up to the
    contract's cap. One row past ``limit`` is fetched so the caller can report
    ``truncated`` when the range is larger (C-002 exportCap).
    """
    conditions = _filter_conditions(query)
    statement = select(AuditEvent)
    if conditions:
        statement = statement.where(*conditions)
    return statement.order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc()).limit(
        limit + 1
    )


async def _insert_event(session: AsyncSession, event: AuditEvent) -> AuditEvent:
    """Append one row and flush it so a failed write fails the transaction now."""
    session.add(event)
    await session.flush()
    return event


async def list_events(session: AsyncSession, query: AuditQuery) -> Sequence[AuditEvent]:
    """Return at most ``query.limit + 1`` rows so the caller can detect a next page."""
    statement = build_list_statement(query)
    result = await session.execute(statement)
    return result.scalars().all()


async def list_export(
    session: AsyncSession, query: AuditQuery, *, limit: int
) -> Sequence[AuditEvent]:
    """Return at most ``limit + 1`` filtered rows for the JSON export."""
    statement = build_export_statement(query, limit=limit)
    result = await session.execute(statement)
    return result.scalars().all()


__all__ = [
    "AuditCursor",
    "AuditQueryError",
    "build_export_statement",
    "build_list_statement",
    "decode_cursor",
    "encode_cursor",
    "list_events",
    "list_export",
]
