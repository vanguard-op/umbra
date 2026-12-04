"""Shared test configuration for the API baseline.

The environment is populated before the application module is imported so settings
validation has the non-secret test values it needs. No test opens a network
connection; the database handle is replaced by a test double in the client fixtures.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# The workspace-wide pytest invocation runs from the repository root, where
# services/api is not on sys.path. Make `import app` resolve for both invocations.
_API_ROOT = Path(__file__).resolve().parents[1]
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://umbra:umbra-dev@localhost:5432/umbra",
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("BUILD_VERSION", "test-build")
os.environ.setdefault("ENVIRONMENT", "test")

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.gateway.dependencies import get_database  # noqa: E402
from app.main import create_app  # noqa: E402
from app.settings import Settings  # noqa: E402


class FakeDatabase:
    """Database stand-in that answers the health probe without a socket."""

    def __init__(self, reachable: bool) -> None:
        self.reachable = reachable

    async def ping(self) -> bool:
        return self.reachable


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    yield from _client_factory(settings, reachable=True)


@pytest.fixture
def degraded_client(settings: Settings) -> Iterator[TestClient]:
    yield from _client_factory(settings, reachable=False)


def _client_factory(settings: Settings, *, reachable: bool) -> Iterator[TestClient]:
    app = create_app(settings)
    app.dependency_overrides[get_database] = lambda: FakeDatabase(reachable)
    client = TestClient(app)
    try:
        yield client
    finally:
        client.close()
