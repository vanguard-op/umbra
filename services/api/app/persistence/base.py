"""Declarative base shared by every module's ORM models.

The naming convention keeps constraint and index names deterministic so an
Alembic revision and the ORM metadata compare cleanly on every database
(SQLite in the test suite, PostgreSQL in deployment).
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Metadata root for the module-owned tables in ``docs/Umbra/schema.md``."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
