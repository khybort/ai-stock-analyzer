"""Database base configuration"""
import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

from src.config import settings


def _adapt_url_for_asyncpg(url: str) -> tuple[str, dict]:
    """Strip libpq-only query params asyncpg can't parse, return clean URL +
    a connect_args fragment that re-applies them in asyncpg's vocabulary.

    Neon ships pooled URLs with ``?sslmode=require&channel_binding=require``
    (libpq syntax). asyncpg uses ``ssl=`` (no ``mode``) and ignores
    ``channel_binding``. Without this rewrite the engine raises
    ``TypeError: connect() got an unexpected keyword argument 'sslmode'``
    on first connect.
    """
    parts = urlsplit(url)
    if not parts.query:
        return url, {}

    kept: list[tuple[str, str]] = []
    extras: dict = {}
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        lower = key.lower()
        if lower == "sslmode":
            extras["ssl"] = value
        elif lower == "channel_binding":
            # asyncpg has no equivalent — drop.
            continue
        else:
            kept.append((key, value))

    clean = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(kept), parts.fragment))
    return clean, extras


_db_url, _ssl_args = _adapt_url_for_asyncpg(settings.DATABASE_URL)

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
    connect_args={"statement_cache_size": 0, **_ssl_args},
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

engine = create_async_engine(_db_url, **_engine_kwargs)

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
