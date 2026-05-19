"""Database base configuration"""
import os

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

from src.config import settings

# Celery workers create a fresh asyncio loop per task; asyncpg connections
# bound to a previous loop cannot be reused safely. Using NullPool forces
# a brand-new connection for every checkout — costs ~5ms but avoids the
# "Future attached to a different loop" class of bugs and prevents
# connection leaks when workers cycle. Detected via env var so FastAPI
# (which has a stable loop) can keep the pooled engine.
_USE_NULLPOOL = os.environ.get("SERVICE_TYPE", "").lower() in {
    "celery-worker",
    "celery-beat",
    "worker",
    "beat",
}

# Neon's pooled endpoint runs PgBouncer in transaction mode, which is
# incompatible with asyncpg's prepared-statement cache (statements live on
# the server connection that PgBouncer rotates between requests). Disabling
# the cache is also harmless against non-pooled Postgres, so we always set
# it. pool_recycle keeps connections fresh across Neon's compute auto-suspend.
_engine_kwargs = dict(
    echo=settings.DATABASE_ECHO,
    future=True,
    connect_args={"statement_cache_size": 0},
)
if _USE_NULLPOOL:
    _engine_kwargs["poolclass"] = NullPool
else:
    _engine_kwargs.update(
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        pool_recycle=300,
    )

engine = create_async_engine(settings.DATABASE_URL, **_engine_kwargs)

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base class for models
Base = declarative_base()


async def get_db() -> AsyncSession:
    """Dependency for getting database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
