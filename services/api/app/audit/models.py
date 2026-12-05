"""The append-only AuditEvent mapping and its mutation guards (NFR-021).

The foundation revision owns the table mapping; this module re-exports it for the
audit package and installs the ORM guards that make the table insert-only for
this service. A retention job in ``services/workers`` removes expired rows
outside the API process; no API code path may update, delete, merge over, or
cascade-delete an audit row.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.persistence.models.audit import AuditEvent

__all__ = ["AuditAppendOnlyError", "AuditEvent"]


class AuditAppendOnlyError(RuntimeError):
    """Raised when code attempts to mutate or delete an audit row."""


def _reject_audit_mutation(session: Session, flush_context: Any, instances: Iterable[Any]) -> None:
    """Fail the flush before SQLAlchemy can update or delete an audit row."""
    for obj in session.dirty:
        if isinstance(obj, AuditEvent):
            raise AuditAppendOnlyError("Audit rows are insert-only; updates are rejected.")
    for obj in session.deleted:
        if isinstance(obj, AuditEvent):
            raise AuditAppendOnlyError("Audit rows are insert-only; deletes are rejected.")


def _reject_bulk_mutation(orm_execute_state: Any) -> None:
    """Reject a bulk UPDATE or DELETE aimed at the audit table."""
    if not (orm_execute_state.is_update or orm_execute_state.is_delete):
        return
    statement = orm_execute_state.statement
    table = getattr(statement, "table", None)
    audit_table = AuditEvent.__table__
    if (
        table is not None
        and table.name == audit_table.name
        and table.metadata is audit_table.metadata
    ):
        raise AuditAppendOnlyError("Audit rows are insert-only; bulk mutations are rejected.")


# Register once per process. The audit package is the only module that touches
# audit rows, so loading it is enough to make the table insert-only.
if not event.contains(Session, "before_flush", _reject_audit_mutation):
    event.listen(Session, "before_flush", _reject_audit_mutation)
if not event.contains(Session, "do_orm_execute", _reject_bulk_mutation):
    event.listen(Session, "do_orm_execute", _reject_bulk_mutation)
