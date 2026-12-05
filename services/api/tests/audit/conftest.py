"""SQLite fixtures for the audit module tests.

The API suite does not open a network connection, so the audit query and
append-only guards run against an in-memory SQLite database created from the ORM
metadata. Importing ``app.audit.models`` installs the guards under test.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

import app.audit.models  # noqa: F401  (installs the append-only guards)
from app.persistence import Base


@pytest.fixture
def audit_engine() -> Iterator[Engine]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def sync_session(audit_engine: Engine) -> Iterator[Session]:
    with Session(audit_engine) as session:
        yield session
