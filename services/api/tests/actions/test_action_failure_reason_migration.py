"""The 0018 migration adds the action failure reason without rewriting history.

An action that failed before revision 12 keeps no invented reason, so the column
is nullable and the migration backfills nothing (C-001 revision 12, FEAT-006).
"""

from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from alembic import command

API_ROOT = Path(__file__).resolve().parents[2]
PREVIOUS_REVISION = "0017_action_plan_versions"


def _config(url: str) -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


def _insert_failed_action(engine) -> None:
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
        connection.execute(
            text(
                "INSERT INTO shadows ("
                "id, user_id, name, tone, status, model_version, created_at"
                ") VALUES ("
                "'shadow-1', 'user-1', 'Dana', 'plain', 'active',"
                " 'test-model', '2026-01-01 00:00:00'"
                ")"
            )
        )
        connection.execute(
            text(
                "INSERT INTO threads ("
                "id, kind, status, disclosure_state, created_at, last_message_at"
                ") VALUES ("
                "'thread-1', 'owner_shadow', 'active', 'labeled',"
                " '2026-01-01 00:00:00', '2026-01-01 00:00:00'"
                ")"
            )
        )
        connection.execute(
            text(
                "INSERT INTO actions ("
                "id, thread_id, actor_shadow_id, owner_user_id, category,"
                " target_service, description, parameters, risk_level, status,"
                " reversible, cost_cents, external_reference, versions,"
                " idempotency_key, created_at, executed_at"
                ") VALUES ("
                "'action-1', 'thread-1', 'shadow-1', 'user-1', 'scheduling',"
                " 'calendar', 'Book a table.', '{}', 'low', 'failed',"
                " 0, 0, NULL, '[]', 'idem-1', '2026-01-01 00:00:00', NULL"
                ")"
            )
        )


def test_existing_failed_actions_keep_a_null_reason(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _config(url)
    command.upgrade(config, PREVIOUS_REVISION)

    engine = create_engine(url)
    try:
        _insert_failed_action(engine)
        command.upgrade(config, "head")

        columns = {
            column["name"]: column
            for column in inspect(engine).get_columns("actions")
        }
        with engine.connect() as connection:
            stored = connection.scalar(
                text("SELECT failure_reason FROM actions WHERE id = 'action-1'")
            )
    finally:
        engine.dispose()

    assert columns["failure_reason"]["nullable"] is True
    assert columns["failure_reason"]["type"].length == 300
    assert stored is None


def test_the_migration_reverses_cleanly(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _config(url)
    command.upgrade(config, PREVIOUS_REVISION)

    engine = create_engine(url)
    try:
        _insert_failed_action(engine)
        command.upgrade(config, "head")
        command.downgrade(config, PREVIOUS_REVISION)

        columns = {
            column["name"]
            for column in inspect(engine).get_columns("actions")
        }
        with engine.connect() as connection:
            retained = connection.scalar(
                text("SELECT description FROM actions WHERE id = 'action-1'")
            )
    finally:
        engine.dispose()

    assert "failure_reason" not in columns
    assert retained == "Book a table."
