"""Declarative base shared by every module's ORM models."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Metadata root for the module-owned tables in ``docs/Umbra/schema.md``."""
