"""Settings require typed, valid values and keep credentials out of their repr."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.settings import Settings


@pytest.fixture(autouse=True)
def _isolate_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://umbra:umbra-dev@localhost:5432/umbra",
    )
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("BUILD_VERSION", "test-build")


def test_database_url_is_required() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url=None)


def test_database_url_must_use_the_async_driver(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://umbra:umbra-dev@localhost:5432/umbra",
    )

    with pytest.raises(ValidationError, match="postgresql\\+asyncpg"):
        Settings(_env_file=None)


def test_redis_url_must_use_redis_scheme(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_URL", "http://localhost:6379/0")

    with pytest.raises(ValidationError, match="redis or rediss"):
        Settings(_env_file=None)


def test_secrets_do_not_appear_in_repr_or_str() -> None:
    settings = Settings(_env_file=None)

    assert "umbra-dev" not in repr(settings)
    assert "umbra-dev" not in str(settings)
    assert settings.database_url.get_secret_value().endswith("@localhost:5432/umbra")
