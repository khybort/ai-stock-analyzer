"""Pytest configuration and fixtures"""
import pytest
import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from src.infrastructure.database.base import Base, get_db
from src.infrastructure.database.repositories.user_repository import UserRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.domain.entities.user import User, UserRole
from src.domain.value_objects.email import Email
from src.domain.value_objects.password import Password


# Test database URL (in-memory SQLite for tests)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Drop all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session"""
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user"""
    user_repo = UserRepository(db_session)
    email = Email("test@example.com")
    password = Password("TestPassword123!")
    
    user = User(
        id=None,
        email=email.value,
        password_hash=password.hash(),
        role=UserRole.FREE,
    )
    
    created_user = await user_repo.create(user)
    return created_user


@pytest.fixture
async def test_admin_user(db_session: AsyncSession) -> User:
    """Create a test admin user"""
    user_repo = UserRepository(db_session)
    email = Email("admin@example.com")
    password = Password("AdminPassword123!")
    
    user = User(
        id=None,
        email=email.value,
        password_hash=password.hash(),
        role=UserRole.ADMIN,
    )
    
    created_user = await user_repo.create(user)
    return created_user


@pytest.fixture
async def test_premium_user(db_session: AsyncSession) -> User:
    """Create a test premium user"""
    user_repo = UserRepository(db_session)
    email = Email("premium@example.com")
    password = Password("PremiumPassword123!")
    
    user = User(
        id=None,
        email=email.value,
        password_hash=password.hash(),
        role=UserRole.PREMIUM,
    )
    
    created_user = await user_repo.create(user)
    return created_user

