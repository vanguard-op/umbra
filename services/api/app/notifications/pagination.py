"""Opaque cursor paging for the owner's digest history (C-001, Screen 27).

The contract keeps cursors opaque and stable for their lifetime. A cursor carries
the sort key of the last row returned — the digest period end and its stable
identifier — so the next page resumes without skipping or repeating a digest.
The list sorts by periodEnd descending.
"""

from __future__ import annotations

import base64
import binascii
import json
from datetime import UTC, datetime

_CURSOR_VERSION = 1


def encode_cursor(timestamp: datetime, identifier: str) -> str:
    """Encode the sort key of the last digest on a page."""
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    payload = {
        "v": _CURSOR_VERSION,
        "t": timestamp.astimezone(UTC).isoformat(),
        "i": identifier,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, str]:
    """Decode a cursor and normalize its timestamp to UTC.

    Raises:
        ValueError: the cursor is not one this module issued.
    """
    padding = "=" * (-len(cursor) % 4)
    try:
        raw = base64.urlsafe_b64decode(f"{cursor}{padding}")
        payload = json.loads(raw)
        if payload.get("v") != _CURSOR_VERSION:
            raise ValueError("unsupported cursor version")
        timestamp = datetime.fromisoformat(str(payload["t"]))
        identifier = str(payload["i"])
    except (KeyError, TypeError, ValueError, binascii.Error) as exc:
        raise ValueError("invalid cursor") from exc
    if not identifier:
        raise ValueError("invalid cursor")
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return timestamp.astimezone(UTC), identifier


__all__ = ["decode_cursor", "encode_cursor"]
