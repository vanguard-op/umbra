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
HEAD_REVISION = "0026_thread_proposals"

EXPECTED_TABLES = {
    "actions",
    "approvals",
    "audit_events",
    "blocks",
    "connections",
    "digest_items",
    "digests",
    "friendship_voices",
    "friend_group_members",
    "friend_groups",
    "friendships",
    "invites",
    "memory_embeddings",
    "message_holds",
    "messages",
    "notification_preferences",
    "passkey_credentials",
    "policy_rules",
    "reports",
    "shadow_memories",
    "shadows",
    "thread_participants",
    "thread_proposals",
    "threads",
    "users",
}

SCHEMA_TABLES = {
    "User": "users",
    "PasskeyCredential": "passkey_credentials",
    "Shadow": "shadows",
    "ShadowMemory": "shadow_memories",
    "Friendship": "friendships",
    "FriendshipVoice": "friendship_voices",
    "Invite": "invites",
    "FriendGroup": "friend_groups",
    "FriendGroupMember": "friend_group_members",
    "PolicyRule": "policy_rules",
    "Thread": "threads",
    "ThreadParticipant": "thread_participants",
    "ThreadProposal": "thread_proposals",
    "Message": "messages",
    "Action": "actions",
    "Approval": "approvals",
    "Connection": "connections",
    "Report": "reports",
    "Block": "blocks",
    "AuditEvent": "audit_events",
    "NotificationPreference": "notification_preferences",
    "Digest": "digests",
    "DigestItem": "digest_items",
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
    # property (architecture: Action Executor). 0014 adds the held-message and
    # report-anonymization properties to schema.md; its generated entity schema
    # refresh is a separate contracts chore.
    extra = {"idempotency_key"}
    if entity == "Report":
        extra |= {"reporter_ref", "source", "hold_id"}
    assert declared <= columns
    assert columns - declared <= extra


def test_message_hold_table_carries_every_declared_property() -> None:
    """``schema.md`` MessageHold backs FEAT-011's held-message review."""
    columns = Base.metadata.tables["message_holds"].c

    assert set(columns.keys()) == {
        "id",
        "message_id",
        "category",
        "severity",
        "reason",
        "status",
        "reviewed_by_user_id",
        "reviewed_at",
        "created_at",
    }
    assert columns["message_id"].nullable is False
    assert columns["category"].nullable is False
    assert columns["reason"].nullable is False
    assert columns["status"].nullable is False
    assert columns["severity"].nullable is True
    assert columns["reviewed_by_user_id"].nullable is True
    assert columns["reviewed_at"].nullable is True

    unique_sets = {
        tuple(sorted(constraint.columns.keys()))
        for constraint in Base.metadata.tables["message_holds"].constraints
        if isinstance(constraint, UniqueConstraint)
    }
    assert ("message_id",) in unique_sets


def test_report_keeps_a_pseudonymous_reference_after_reporter_deletion() -> None:
    """FEAT-010/NFR-036: the account link is nullable and clears on deletion."""
    columns = Base.metadata.tables["reports"].c

    assert columns["reporter_user_id"].nullable is True
    assert columns["reporter_ref"].nullable is True
    assert columns["source"].nullable is False
    assert columns["hold_id"].nullable is True
    foreign_keys = {
        foreign_key.parent.name: foreign_key
        for foreign_key in Base.metadata.tables["reports"].foreign_keys
    }
    assert foreign_keys["reporter_user_id"].ondelete == "SET NULL"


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


def test_message_holds_migration_upgrades_from_the_previous_head(
    tmp_path: Path,
) -> None:
    """An existing report gains a reporterRef and survives its reporter's deletion."""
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
                    "'user-1', 'Jonas Weber', 'jonas@example.com', NULL,"
                    " 'en-US', 'user', '2026-01-01 00:00:00', 'active',"
                    " '2026-01-01 00:00:00'"
                    ")"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO threads ("
                    "id, kind, status, disclosure_state, created_at, last_message_at"
                    ") VALUES ("
                    "'thread-1', 'shadow_shadow', 'active', 'labeled',"
                    " '2026-01-01 00:00:00', '2026-01-01 00:00:00'"
                    ")"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO messages ("
                    "id, thread_id, sender_type, sender_user_id, sender_shadow_id,"
                    " body, disclosure_label, status, created_at"
                    ") VALUES ("
                    "'message-1', 'thread-1', 'system', NULL, NULL,"
                    " 'A reportable message.', '', 'delivered',"
                    " '2026-01-01 00:00:00'"
                    ")"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO reports ("
                    "id, reporter_user_id, thread_id, message_id, category, detail,"
                    " status, created_at, resolved_at"
                    ") VALUES ("
                    "'report-1', 'user-1', 'thread-1', 'message-1', 'harassment',"
                    " 'It kept going.', 'open', '2026-01-01 00:00:00', NULL"
                    ")"
                )
            )

        command.upgrade(config, "head")

        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        report_columns = {
            column["name"]: column for column in inspector.get_columns("reports")
        }
        foreign_keys = {
            foreign_key["name"]: foreign_key
            for foreign_key in inspector.get_foreign_keys("reports")
        }
        with engine.connect() as connection:
            connection.execute(text("PRAGMA foreign_keys=ON"))
            connection.commit()
            report = connection.execute(
                text(
                    "SELECT reporter_user_id, reporter_ref, source, hold_id"
                    " FROM reports WHERE id = 'report-1'"
                )
            ).one()
            connection.execute(
                text(
                    "INSERT INTO messages ("
                    "id, thread_id, sender_type, sender_user_id, sender_shadow_id,"
                    " body, disclosure_label, status, created_at"
                    ") VALUES ("
                    "'message-held', 'thread-1', 'system', NULL, NULL,"
                    " 'Withheld by the safety check.', 'System notice', 'held',"
                    " '2026-01-01 00:00:00'"
                    ")"
                )
            )
            connection.execute(text("DELETE FROM users WHERE id = 'user-1'"))
            connection.commit()
            after_delete = connection.execute(
                text(
                    "SELECT reporter_user_id, reporter_ref FROM reports"
                    " WHERE id = 'report-1'"
                )
            ).one()
    finally:
        engine.dispose()

    assert "message_holds" in tables
    assert report_columns["reporter_user_id"]["nullable"] is True
    assert report_columns["reporter_ref"]["nullable"] is True
    assert report_columns["source"]["nullable"] is False
    assert report_columns["hold_id"]["nullable"] is True
    assert (
        foreign_keys["fk_reports_reporter_user_id_users"]["options"]["ondelete"]
        == "SET NULL"
    )
    assert report[0] == "user-1"
    assert report[1]
    assert report[2] == "user"
    assert report[3] is None
    assert after_delete == (None, report[1])


def test_user_time_zone_migration_defaults_existing_accounts(tmp_path: Path) -> None:
    """An account that predates C-001 revision 3 starts at Etc/UTC."""
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0014_message_holds")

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


def test_shadow_voice_migration_defaults_existing_rows(tmp_path: Path) -> None:
    """A shadow that predates C-001 revision 16 starts at the specified defaults."""
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _alembic_config()
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0021_message_memory_outcome")

    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users ("
                    "id, display_name, email, photo_url, locale, role,"
                    " age_attested_at, status, created_at, time_zone"
                    ") VALUES ("
                    "'user-1', 'Dana Whitfield', 'dana@example.com', NULL,"
                    " 'en-US', 'user', '2026-01-01 00:00:00', 'active',"
                    " '2026-01-01 00:00:00', 'Etc/UTC'"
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

        command.upgrade(config, "head")

        inspector = inspect(engine)
        voice_columns = {
            column["name"] for column in inspector.get_columns("friendship_voices")
        }
        with engine.connect() as connection:
            defaults = connection.execute(
                text(
                    "SELECT formality, reply_length, emoji_use"
                    " FROM shadows WHERE id = 'shadow-1'"
                )
            ).one()
    finally:
        engine.dispose()

    assert voice_columns == {
        "id",
        "user_id",
        "friendship_id",
        "tone",
        "formality",
        "reply_length",
        "emoji_use",
        "created_at",
        "updated_at",
    }
    assert defaults == ("neutral", "balanced", "sparing")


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
