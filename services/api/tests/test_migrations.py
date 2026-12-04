"""Migration harness metadata: one baseline revision and an empty Phase 0 schema."""

from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from app.persistence.base import Base

API_ROOT = Path(__file__).resolve().parents[1]


def _alembic_config() -> Config:
    return Config(str(API_ROOT / "alembic.ini"))


def test_alembic_script_location_resolves_to_the_api_package() -> None:
    config = _alembic_config()

    script_location = config.get_main_option("script_location")

    assert script_location is not None
    assert Path(script_location).resolve() == (API_ROOT / "alembic").resolve()


def test_alembic_ini_carries_no_credential() -> None:
    assert not _alembic_config().get_main_option("sqlalchemy.url")


def test_single_baseline_revision_has_no_parent() -> None:
    script = ScriptDirectory.from_config(_alembic_config())

    assert script.get_heads() == ["0001_baseline"]
    revision = script.get_revision("0001_baseline")
    assert revision is not None
    assert revision.down_revision is None


def test_phase_zero_declares_no_entity_tables() -> None:
    # Entity tables land with the feature that owns them; this guard keeps the
    # baseline honest until a domain module registers its metadata.
    assert Base.metadata.tables == {}
