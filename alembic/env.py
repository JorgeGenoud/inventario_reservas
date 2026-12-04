"""Alembic environment configuration for MariaDB and Microsoft SQL Server migrations."""
import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

# Ensure both project root and backend/ are on sys.path
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_backend_dir = os.path.join(_project_root, "backend")
for _p in (_backend_dir, _project_root):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from src.config.database import Base  # noqa: E402
from src.config.settings import settings  # noqa: E402
from src.infrastructure.persistence import models  # noqa: E401, E402

config = context.config

# Allow explicit -x dbms=sqlserver|mariadb or sqlalchemy.url override for offline SQL generation
_x_args = context.get_x_argument(as_dictionary=True)
_override_dbms = _x_args.get("dbms")
if _override_dbms:
    _creds = settings.to_database_credentials(force_dbms=_override_dbms)
    _strategy = settings.database_strategy if _override_dbms == settings.active_dbms else (
        __import__(
            "src.infrastructure.config.database_dialects", fromlist=["default_dialect_registry"]
        ).default_dialect_registry.resolve(_override_dbms)
    )
    _resolved_url = _strategy.build_sync_url(_creds) if context.is_offline_mode() else _strategy.build_async_url(_creds)
else:
    _resolved_url = settings.database_url_sync if context.is_offline_mode() else settings.database_url_async

config.set_main_option("sqlalchemy.url", _resolved_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (generates SQL without DB connection)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with a live database connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode with async engine."""
    connectable = create_async_engine(
        settings.database_url_async_object,
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    import asyncio

    asyncio.run(run_migrations_online())
