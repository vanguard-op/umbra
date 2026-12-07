"""The 0019 migration widens the mirrored connection provider to Stripe.

The connector is the authority for a Stripe grant and its vault reference; the
table keeps only a mirror row a provider lifecycle event may name. The widened
check accepts that row, and the downgrade keeps every Google and Microsoft row
(C-001, C-006, FEAT-006, NFR-039).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from alembic import command

API_ROOT = Path(__file__).resolve().parents[2]
PREVIOUS_REVISION = "0018_action_failure_reason"


def _config(url: str) -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


def _insert_user(engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users ("
                "id, display_name, email, photo_url, locale, role,"
                " age_attested_at, status, created_at"
                ") VALUES ("
                "'user-1', 'Dana Whitfield', 'dana@example.com', NULL,"
                " 'en-US', 'user', '2026-01-01 00:00:00', 'active',"
                " '2026-01-01 00:00:00'"
                ")"
            )
        )


def _insert_connection(engine, *, provider: str, identifier: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO connections ("
                "id, user_id, provider, scopes, status, token_ref,"
                " connected_at, revoked_at"
                ") VALUES ("
                ":id, 'user-1', :provider, 'calendar', 'active', NULL,"
                " '2026-01-01 00:00:00', NULL"
                ")"
            ),
            {"id": identifier, "provider": provider},
        )


def test_an_existing_google_grant_survives_and_stripe_is_accepted(
    tmp_path: Path,
) -> None:
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _config(url)
    command.upgrade(config, PREVIOUS_REVISION)

    engine = create_engine(url)
    try:
        _insert_user(engine)
        _insert_connection(engine, provider="google", identifier="connection-1")
        command.upgrade(config, "head")

        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO connections ("
                    "id, user_id, provider, scopes, status, token_ref,"
                    " connected_at, revoked_at"
                    ") VALUES ("
                    "'connection-stripe', 'user-1', 'stripe', 'stripe.charge',"
                    " 'active', NULL, '2026-01-02 00:00:00', NULL"
                    ")"
                )
            )

        with engine.connect() as connection:
            providers = dict(
                connection.execute(
                    text("SELECT id, provider FROM connections ORDER BY id")
                ).all()
            )
    finally:
        engine.dispose()

    assert providers == {
        "connection-1": "google",
        "connection-stripe": "stripe",
    }


def test_the_migration_reverses_cleanly_and_keeps_other_rows(
    tmp_path: Path,
) -> None:
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _config(url)
    command.upgrade(config, PREVIOUS_REVISION)

    engine = create_engine(url)
    try:
        _insert_user(engine)
        _insert_connection(engine, provider="microsoft", identifier="connection-2")
        command.upgrade(config, "head")
        _insert_connection(engine, provider="stripe", identifier="connection-3")
        command.downgrade(config, PREVIOUS_REVISION)

        with engine.connect() as connection:
            rows = connection.execute(
                text("SELECT id, provider FROM connections")
            ).all()
        with pytest.raises(IntegrityError):
            _insert_connection(engine, provider="stripe", identifier="connection-4")
    finally:
        engine.dispose()

    assert rows == [("connection-2", "microsoft")]


def test_the_widened_check_is_part_of_the_table(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _config(url)
    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            ddl = connection.execute(
                text(
                    "SELECT sql FROM sqlite_master "
                    "WHERE type = 'table' AND name = 'connections'"
                )
            ).scalar_one()
        columns = {column["name"] for column in inspect(engine).get_columns("connections")}
    finally:
        engine.dispose()

    assert "stripe" in ddl
    assert "provider" in columns
