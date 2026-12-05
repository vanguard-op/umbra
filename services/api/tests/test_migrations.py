"""Migration chain and the Phase 1 schema spine.

One test proves the deployed chain runs from an empty database and matches the
ORM metadata. The remaining assertions keep the chain linear and the entity set
honest against ``docs/Umbra/schema.md``.
"""

from __future__ import annotations

import io
import json
import logging
import re
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import UniqueConstraint, create_engine, inspect, text

from alembic import command
from app.memory.index import memory_embeddings
from app.persistence import Base
from app.persistence.models import Action

API_ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_DIR = API_ROOT.parents[1] / ".contracts" / "schemas"
HEAD_REVISION = "0014_user_time_zone"

EXPECTED_TABLES = {
    "actions",
    "approvals",
    "audit_events",
    "blocks",
    "friend_group_members",
    "friend_groups",
    "friendships",
    "invites",
    "memory_embeddings",
    "messages",
    "notification_preferences",
    "passkey_credentials",
    "policy_rules",
    "reports",
    "shadow_memories",
    "shadows",
    "thread_participants",
    "threads",
    "users",
}

# Connection belongs to the Phase 2 execution path and is not part of this spine.
SCHEMA_TABLES = {
    "User": "users",
    "PasskeyCredential": "passkey_credentials",
    "Shadow": "shadows",
    "ShadowMemory": "shadow_memories",
    "Friendship": "friendships",
    "Invite": "invites",
    "FriendGroup": "friend_groups",
    "FriendGroupMember": "friend_group_members",
    "PolicyRule": "policy_rules",
    "Thread": "threads",
    "ThreadParticipant": "thread_participants",
    "Message": "messages",
    "Action": "actions",
    "Approval": "approvals",
    "Report": "reports",
    "Block": "blocks",
    "AuditEvent": "audit_events",
    "NotificationPreference": "notification_preferences",
}


def _camel_to_snake(name: str) -> str:
    first = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()


def _alembic_config() -> Config:
    return Config(str(API_ROOT / "alembic.ini"))


def test_alembic_script_location_resolves_to_the_api_package() -> None:
    config = _alembic_config()

    script_location = config.get_main_option("script_location")

    assert script_location is not None
    assert Path(script_location).resolve() == (API_ROOT / "alembic").resolve()


def test_alembic_ini_carries_no_credential() -> None:
    assert not _alembic_config().get_main_option("sqlalchemy.url")


def test_revision_chain_is_linear_from_the_baseline() -> None:
    script = ScriptDirectory.from_config(_alembic_config())

    assert script.get_heads() == [HEAD_REVISION]
    revisions = list(script.walk_revisions())
    assert [revision.revision for revision in revisions][-1] == "0001_baseline"
    for revision in revisions:
        if revision.revision == "0001_baseline":
            assert revision.down_revision is None
        else:
            assert isinstance(revision.down_revision, str)


def test_phase_one_declares_every_schema_entity() -> None:
    assert set(Base.metadata.tables) == EXPECTED_TABLES


@pytest.mark.parametrize(("entity", "table_name"), sorted(SCHEMA_TABLES.items()))
def test_every_entity_property_exists_on_its_table(entity: str, table_name: str) -> None:
    schema = json.loads((CONTRACTS_DIR / f"{entity}.json").read_text())
    declared = {_camel_to_snake(name) for name in schema["properties"]}
    columns = set(Base.metadata.tables[table_name].c.keys())

    # idempotency_key is an internal execution guard on Action, not an entity
    # property (architecture: Action Executor).
    assert declared <= columns
    assert columns - declared <= {"idempotency_key"}


def test_passkey_credential_table_carries_every_declared_property() -> None:
    """``schema.md`` PasskeyCredential backed FEAT-001's persistent directory."""
    columns = Base.metadata.tables["passkey_credentials"].c

    assert set(columns.keys()) == {
        "id",
        "user_id",
        "credential_id",
        "public_key",
        "signature_counter",
        "transports",
        "created_at",
        "last_used_at",
    }
    assert columns["credential_id"].nullable is False
    assert columns["signature_counter"].nullable is False
    assert columns["last_used_at"].nullable is False


def test_action_idempotency_key_is_required_and_unique() -> None:
    table = Action.__table__
    column = table.c.idempotency_key

    assert column.nullable is False
    unique_sets = {
        tuple(sorted(constraint.columns.keys()))
        for constraint in table.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    assert ("idempotency_key",) in unique_sets


def test_migrations_run_from_an_empty_database_and_match_orm_metadata(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "umbra.sqlite3"
    url = f"sqlite:///{database_path}"
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", url)

    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert EXPECTED_TABLES <= tables

        with engine.connect() as connection:
            context = MigrationContext.configure(
                connection,
                opts={"compare_type": True},
            )
            diff = compare_metadata(context, Base.metadata)
    finally:
        engine.dispose()

    assert diff == []


def test_passkey_migration_upgrades_from_the_previous_head(tmp_path: Path) -> None:
    """An existing active account survives the pending-aware upgrade."""
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0010_notification_preferences")

    engine = create_engine(url)
    try:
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

        command.upgrade(config, "head")

        columns = {
            column["name"]: column for column in inspect(engine).get_columns("users")
        }
        assert columns["age_attested_at"]["nullable"] is True
        assert "passkey_credentials" in inspect(engine).get_table_names()
        with engine.connect() as connection:
            retained = connection.scalar(
                text("SELECT email FROM users WHERE id = 'user-1'")
            )
        assert retained == "dana@example.com"
    finally:
        engine.dispose()


def test_a_fresh_database_is_migrated_with_the_memory_vector_index(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "umbra.sqlite3"
    url = f"sqlite:///{database_path}"
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", url)

    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        inspector = inspect(engine)
        columns = {
            column["name"]: column
            for column in inspector.get_columns("memory_embeddings")
        }
        indexes = {index["name"] for index in inspector.get_indexes("memory_embeddings")}
    finally:
        engine.dispose()

    assert set(columns) == set(memory_embeddings.c.keys())
    assert columns["memory_id"]["primary_key"]
    assert "ix_memory_embeddings_shadow" in indexes


def test_memory_source_message_migration_upgrades_from_the_previous_head(
    tmp_path: Path,
) -> None:
    """An existing memory keeps its statement and gains a nullable source-message link."""
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0012_memory_vector_index")

    engine = create_engine(url)
    try:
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
                    "INSERT INTO shadow_memories ("
                    "id, shadow_id, kind, content, source_thread_id, confidence,"
                    " status, created_at, updated_at"
                    ") VALUES ("
                    "'memory-1', 'shadow-1', 'preference', 'I prefer morning meetings.',"
                    " 'thread-1', 0.8, 'active', '2026-01-01 00:00:00',"
                    " '2026-01-01 00:00:00'"
                    ")"
                )
            )

        command.upgrade(config, "head")

        inspector = inspect(engine)
        columns = {column["name"]: column for column in inspector.get_columns("shadow_memories")}
        foreign_keys = {
            foreign_key["name"]: foreign_key
            for foreign_key in inspector.get_foreign_keys("shadow_memories")
        }
        indexes = {index["name"] for index in inspector.get_indexes("shadow_memories")}
        with engine.connect() as connection:
            retained = connection.execute(
                text(
                    "SELECT content, source_thread_id, source_message_id "
                    "FROM shadow_memories WHERE id = 'memory-1'"
                )
            ).one()
    finally:
        engine.dispose()

    assert columns["source_message_id"]["nullable"] is True
    assert (
        foreign_keys["fk_shadow_memories_source_message_id_messages"]["referred_table"]
        == "messages"
    )
    assert (
        foreign_keys["fk_shadow_memories_source_message_id_messages"]["options"]["ondelete"]
        == "SET NULL"
    )
    assert "ix_shadow_memories_source_message_id" in indexes
    assert retained == ("I prefer morning meetings.", "thread-1", None)


def test_user_time_zone_migration_defaults_existing_accounts(tmp_path: Path) -> None:
    """An account that predates C-001 revision 3 starts at Etc/UTC."""
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0013_memory_source_message")

    engine = create_engine(url)
    try:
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

        command.upgrade(config, "head")

        columns = {
            column["name"]: column for column in inspect(engine).get_columns("users")
        }
        with engine.connect() as connection:
            stored = connection.scalar(
                text("SELECT time_zone FROM users WHERE id = 'user-1'")
            )
    finally:
        engine.dispose()

    assert columns["time_zone"]["nullable"] is False
    assert stored == "Etc/UTC"


def test_alembic_logging_configuration_keeps_existing_loggers(
    tmp_path: Path,
) -> None:
    """Alembic's ini logging setup must not disable another service's logger."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    logger = logging.getLogger("tests.alembic")
    logger.handlers = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.disabled = False
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", f"sqlite:///{tmp_path / 'umbra.sqlite3'}")

    try:
        command.upgrade(config, "head")
        logger.info("still enabled after migration")
    finally:
        logger.handlers = []
        logger.disabled = False

    assert "still enabled after migration" in stream.getvalue()


@pytest.mark.parametrize("revision", ["0001_baseline", HEAD_REVISION])
def test_named_revisions_exist(revision: str) -> None:
    script = ScriptDirectory.from_config(_alembic_config())

    assert script.get_revision(revision) is not None
