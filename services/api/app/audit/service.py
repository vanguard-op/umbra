"""The single audit write path and read query (NFR-021, FEAT-011 AC5).

Every privileged action calls one of these functions inside its own unit of
work. The entry is flushed before the privileged transaction commits, so an
unavailable audit store raises, rolls the transaction back, and blocks the
action. Callers never commit from here; the request's unit of work owns the
boundary.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import repository
from app.audit.models import AuditEvent
from app.audit.schemas import AuditEntry, AuditEventPage, AuditEventRead, AuditQuery
from app.persistence.models._common import new_identifier, utcnow
from app.persistence.models.enums import ActorRole, AuditTargetType

ACTION_CLEAR_REPORT_HOLD = "clear_report_hold"
ACTION_SUSPEND_SHADOW = "suspend_shadow"
ACTION_SUSPEND_USER = "suspend_user"

# C-002 exportCap: the JSON audit export returns at most 10,000 rows.
EXPORT_LIMIT = 10_000

_SUSPENSION_TARGETS = frozenset({AuditTargetType.SHADOW, AuditTargetType.USER})


class AuditActionError(ValueError):
    """Raised when an action cannot be audited against the supplied target."""


async def record(session: AsyncSession, entry: AuditEntry) -> AuditEventRead:
    """Append one validated audit entry and flush it in the caller's transaction."""
    event = AuditEvent(
        id=new_identifier(),
        actor_id=entry.actor_id,
        actor_role=entry.actor_role,
        action=entry.action,
        target_type=entry.target_type,
        target_id=entry.target_id,
        reason=entry.reason,
        created_at=utcnow(),
    )
    await repository._insert_event(session, event)
    return AuditEventRead.model_validate(event)


async def record_hold_clearance(
    session: AsyncSession,
    *,
    actor_id: str,
    actor_role: ActorRole,
    target_id: str,
    reason: str,
    target_type: AuditTargetType = AuditTargetType.REPORT,
) -> AuditEventRead:
    """Audit a reviewer clearing a safety hold before the message may send."""
    entry = AuditEntry(
        actor_id=actor_id,
        actor_role=actor_role,
        action=ACTION_CLEAR_REPORT_HOLD,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
    )
    return await record(session, entry)


async def record_suspension(
    session: AsyncSession,
    *,
    actor_id: str,
    actor_role: ActorRole,
    target_type: AuditTargetType,
    target_id: str,
    reason: str,
) -> AuditEventRead:
    """Audit a staff suspension of a shadow or an account."""
    if target_type not in _SUSPENSION_TARGETS:
        raise AuditActionError("A suspension targets a user or a shadow.")
    action = (
        ACTION_SUSPEND_SHADOW
        if target_type is AuditTargetType.SHADOW
        else ACTION_SUSPEND_USER
    )
    entry = AuditEntry(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
    )
    return await record(session, entry)


async def query_events(session: AsyncSession, query: AuditQuery) -> AuditEventPage:
    """Read one newest-first cursor page of audit entries."""
    rows: Sequence[AuditEvent] = await repository.list_events(session, query)
    items = list(rows[: query.limit])
    next_cursor = repository.encode_cursor(items[-1]) if len(rows) > query.limit else None
    return AuditEventPage(
        items=[AuditEventRead.model_validate(row) for row in items],
        nextCursor=next_cursor,
    )


async def export_events(
    session: AsyncSession, query: AuditQuery
) -> tuple[list[AuditEventRead], bool]:
    """Read the filtered audit range up to the export cap, newest first.

    ``truncated`` is true when the range holds more rows than the cap. The
    export never pages, so no cursor is applied.
    """
    rows: Sequence[AuditEvent] = await repository.list_export(
        session, query, limit=EXPORT_LIMIT
    )
    truncated = len(rows) > EXPORT_LIMIT
    return (
        [AuditEventRead.model_validate(row) for row in rows[:EXPORT_LIMIT]],
        truncated,
    )


__all__ = [
    "ACTION_CLEAR_REPORT_HOLD",
    "ACTION_SUSPEND_SHADOW",
    "ACTION_SUSPEND_USER",
    "EXPORT_LIMIT",
    "AuditActionError",
    "export_events",
    "query_events",
    "record",
    "record_hold_clearance",
    "record_suspension",
]
