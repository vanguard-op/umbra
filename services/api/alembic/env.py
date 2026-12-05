"""Alembic environment for the async SQLAlchemy engine.

The URL comes from the same typed settings the application uses, so a migration
and the running gateway always target the same store (NFR-017). The test suite
sets ``sqlalchemy.url`` on the config to point a throwaway database at the same
migration chain.
"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context
from app.memory.index import memory_embeddings  # noqa: F401  (registers its table on Base)
from app.persistence import Base
from app.settings import get_settings

config = context.config

if config.config_file_name is not None:
    # Alembic's ini logging config names only its own loggers. Do not disable
    # loggers that other workspace services or the test runner already own.
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def _database_url() -> str:
    """Return an explicit test URL when set, otherwise the process settings."""
    configured = config.get_main_option("sqlalchemy.url")
    if configured:
        return configured
    return get_settings().database_url.get_secret_value()


# ConfigParser treats percent signs specially; escape them for the option value.
config.set_main_option("sqlalchemy.url", _database_url().replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Emit SQL without opening a connection."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    url = _database_url()
    if url.startswith(("sqlite://", "sqlite+pysqlite://")):
        # The migration match test uses a throwaway SQLite file through the
        # standard driver; the async engine has no SQLite dialect without an
        # extra package.
        from sqlalchemy import create_engine

        engine = create_engine(url, poolclass=pool.NullPool)
        try:
            with engine.connect() as connection:
                do_run_migrations(connection)
        finally:
            engine.dispose()
        return
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
