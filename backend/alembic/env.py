"""Alembic environment configuration"""
import asyncio
from logging.config import fileConfig

from sqlalchemy import pool

from alembic import context
from src.config import settings

# Import models and base
from src.infrastructure.database.base import Base
from src.infrastructure.database.models import *  # noqa

# this is the Alembic Config object
config = context.config

# Override sqlalchemy.url with settings
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("+asyncpg", ""))

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    """Run migrations with connection"""
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    from sqlalchemy.ext.asyncio import create_async_engine

    # Reuse the same libpq → asyncpg URL rewrite as the app engine so Neon's
    # ?sslmode=require doesn't blow up alembic.
    from src.infrastructure.database.base import _adapt_url_for_asyncpg

    database_url, ssl_args = _adapt_url_for_asyncpg(settings.DATABASE_URL)

    connectable = create_async_engine(
        database_url,
        poolclass=pool.NullPool,
        future=True,
        connect_args={"statement_cache_size": 0, **ssl_args},  # Neon pooler compat
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
