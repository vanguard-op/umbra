"""Opaque keyset cursors for the report list (C-001).

A report page is ordered by ``created_at`` and ``id`` so a row inserted between
two pages never shifts the result set. The cursor carries both values in a
base64 JSON envelope the client never interprets.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from datetime import datetime

from app.persistence.models.safety import Report


class ReportCursorError(ValueError):
    """Raised when a caller supplies a cursor this module did not emit."""


@dataclass(frozen=True)
class ReportCursor:
    """Decoded keyset position: creation time plus the row identifier."""

    created_at: datetime
    report_id: str


def encode_cursor(report: Report) -> str:
    payload = json.dumps(
        {"createdAt": report.created_at.isoformat(), "id": report.id},
        separators=(",", ":"),
    )
    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")


def decode_cursor(cursor: str) -> ReportCursor:
    """Decode an opaque cursor, rejecting anything this module did not emit."""
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        payload = json.loads(raw)
        created_at = datetime.fromisoformat(payload["createdAt"])
        report_id = payload["id"]
    except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
        raise ReportCursorError("The report cursor is not readable.") from exc
    if not isinstance(report_id, str) or not report_id:
        raise ReportCursorError("The report cursor is not readable.")
    return ReportCursor(created_at=created_at, report_id=report_id)


__all__ = ["ReportCursor", "ReportCursorError", "decode_cursor", "encode_cursor"]
