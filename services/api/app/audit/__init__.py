"""Append-only audit path for privileged actions (NFR-021, FEAT-011 AC5).

``record`` is the only write path. The module also exposes the named
hold-clearance and suspension writers the admin surface calls, plus the
newest-first audit query. Importing this package installs the ORM guards that
reject every update or delete of an audit row.
"""

from __future__ import annotations

from app.audit.models import AuditAppendOnlyError, AuditEvent
from app.audit.schemas import AuditEntry, AuditEventPage, AuditEventRead, AuditQuery
from app.audit.service import (
    ACTION_CLEAR_REPORT_HOLD,
    ACTION_SUSPEND_SHADOW,
    ACTION_SUSPEND_USER,
    EXPORT_LIMIT,
    AuditActionError,
    export_events,
    query_events,
    record,
    record_hold_clearance,
    record_suspension,
)

__all__ = [
    "ACTION_CLEAR_REPORT_HOLD",
    "ACTION_SUSPEND_SHADOW",
    "ACTION_SUSPEND_USER",
    "EXPORT_LIMIT",
    "AuditActionError",
    "AuditAppendOnlyError",
    "AuditEntry",
    "AuditEvent",
    "AuditEventPage",
    "AuditEventRead",
    "AuditQuery",
    "export_events",
    "query_events",
    "record",
    "record_hold_clearance",
    "record_suspension",
]
