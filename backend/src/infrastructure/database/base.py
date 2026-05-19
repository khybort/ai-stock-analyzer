"""Database base configuration"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from src.config import settings

# Neon's pooled endpoint runs PgBouncer in transaction mode, which is
# incompatible with asyncpg's prepared-statement cache (statements live on
# the server connection that PgBouncer rotates between requests). Disabling
# the cache is also harmless against non-pooled Postgres, so we always set
# it. pool_recycle keeps connections fresh across Neon's compute auto-suspend.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    future=True,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=300,
    connect_args={"statement_cache_size": 0},
)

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

