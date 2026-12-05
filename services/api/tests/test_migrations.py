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
from sqlalchemy import UniqueConstraint, create_engine, inspect

from alembic import command
from app.persistence import Base
from app.persistence.models import Action

API_ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_DIR = API_ROOT.parents[1] / ".contracts" / "schemas"
HEAD_REVISION = "0010_notification_preferences"

EXPECTED_TABLES = {
    "actions",
    "approvals",
    "audit_events",
    "blocks",
    "friend_group_members",
    "friend_groups",
    "friendships",
    "invites",
    "messages",
    "notification_preferences",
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
