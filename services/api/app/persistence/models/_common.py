"""Shared column helpers for the schema spine.

Identifiers are opaque strings and timestamps are ISO-8601 UTC values (C-001).
Keeping both in one place stops a module from inventing a second identifier or
clock convention.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import Enum


def new_identifier() -> str:
    """Return a fresh opaque identifier for a primary key."""
    return str(uuid4())


def utcnow() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(UTC)


def enum_type(enum_class: type[StrEnum], name: str) -> Enum:
    """Build a portable enum column type that stores the declared string value.

    ``schema.md`` declares lower-case values (``trust_safety``, ``one_time``).
    Storing the value rather than the Python member name keeps a database row,
    the API payload, and a check constraint in the same vocabulary.
    """
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda members: [member.value for member in members],
    )
