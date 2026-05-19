"""Database seed — creates the admin user on first deploy.

Runs automatically via docker-entrypoint.sh before the server starts.
Safe to re-run: skips creation if admin email already exists.

Environment variables (all optional, fall back to safe defaults):
  ADMIN_EMAIL     — defaults to admin@stockanalyzer.com
  ADMIN_PASSWORD  — defaults to Admin123!  (change in production)
"""
import asyncio
import logging
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities.user import UserRole
from src.domain.value_objects.password import Password
from src.infrastructure.database.models.user import UserModel

logger = logging.getLogger(__name__)

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@stockanalyzer.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin123!")


async def seed(database_url: str) -> None:
    # Strip libpq-only ?sslmode=… etc. so asyncpg accepts the URL.
    from src.infrastructure.database.base import _adapt_url_for_asyncpg

    clean_url, ssl_args = _adapt_url_for_asyncpg(database_url)
    engine = create_async_engine(
        clean_url,
        echo=False,
        connect_args={"statement_cache_size": 0, **ssl_args},
    )
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        result = await session.execute(select(UserModel).where(UserModel.email == ADMIN_EMAIL))
        if result.scalar_one_or_none():
            logger.info("Seed: admin user already exists, skipping.")
            return

        password = Password(ADMIN_PASSWORD)
        user_model = UserModel(
            email=ADMIN_EMAIL,
            password_hash=password.hashed_value,
            role=UserRole.ADMIN,
        )
        session.add(user_model)
        await session.commit()
        logger.info("Seed: admin user created → %s", ADMIN_EMAIL)

    await engine.dispose()


if __name__ == "__main__":
    from src.config import settings

    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed(settings.DATABASE_URL))
