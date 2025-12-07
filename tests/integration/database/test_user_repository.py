"""Integration tests for UserRepository"""
import pytest
from src.infrastructure.database.repositories.user_repository import UserRepository
from src.domain.entities.user import User, UserRole
from src.domain.value_objects.email import Email
from src.domain.value_objects.password import Password


@pytest.mark.integration
class TestUserRepository:
    """Integration tests for UserRepository"""
    
    @pytest.mark.asyncio
    async def test_create_user(self, db_session):
        """Test creating a user"""
        repo = UserRepository(db_session)
        email = Email("newuser@example.com")
        password = Password("TestPassword123!")
        
        user = User(
            id=None,
            email=email.value,
            password_hash=password.hash(),
            role=UserRole.FREE,
        )
        
        created_user = await repo.create(user)
        
        assert created_user.id is not None
        assert created_user.email == "newuser@example.com"
        assert created_user.role == UserRole.FREE
    
    @pytest.mark.asyncio
    async def test_get_user_by_id(self, db_session, test_user):
        """Test getting user by ID"""
        repo = UserRepository(db_session)
        user = await repo.get_by_id(test_user.id)
        
        assert user is not None
        assert user.id == test_user.id
        assert user.email == test_user.email
    
    @pytest.mark.asyncio
    async def test_get_user_by_email(self, db_session, test_user):
        """Test getting user by email"""
        repo = UserRepository(db_session)
        email = Email(test_user.email)
        user = await repo.get_by_email(email)
        
        assert user is not None
        assert user.email == test_user.email
    
    @pytest.mark.asyncio
    async def test_update_user(self, db_session, test_user):
        """Test updating user"""
        repo = UserRepository(db_session)
        
        # Update role
        test_user.update_role(UserRole.PREMIUM)
        updated_user = await repo.update(test_user)
        
        assert updated_user.role == UserRole.PREMIUM
        assert updated_user.id == test_user.id
    
    @pytest.mark.asyncio
    async def test_get_users_by_role(self, db_session):
        """Test getting users by role"""
        repo = UserRepository(db_session)
        
        # Create users with different roles
        admin_email = Email("admin@example.com")
        admin_password = Password("AdminPass123!")
        admin_user = User(
            id=None,
            email=admin_email.value,
            password_hash=admin_password.hash(),
            role=UserRole.ADMIN,
        )
        await repo.create(admin_user)
        
        # Get admin users
        admin_users = await repo.get_by_role(UserRole.ADMIN)
        
        assert len(admin_users) >= 1
        assert all(user.role == UserRole.ADMIN for user in admin_users)
    
    @pytest.mark.asyncio
    async def test_user_exists(self, db_session, test_user):
        """Test checking if user exists"""
        repo = UserRepository(db_session)
        email = Email(test_user.email)
        
        assert await repo.exists(email) is True
        
        non_existent_email = Email("nonexistent@example.com")
        assert await repo.exists(non_existent_email) is False
    
    @pytest.mark.asyncio
    async def test_get_all_users(self, db_session):
        """Test getting all users with pagination"""
        repo = UserRepository(db_session)
        
        # Create multiple users
        for i in range(5):
            email = Email(f"user{i}@example.com")
            password = Password("TestPassword123!")
            user = User(
                id=None,
                email=email.value,
                password_hash=password.hash(),
                role=UserRole.FREE,
            )
            await repo.create(user)
        
        # Get all users
        users = await repo.get_all(limit=10, offset=0)
        
        assert len(users) >= 5
    
    @pytest.mark.asyncio
    async def test_count_users(self, db_session):
        """Test counting users"""
        repo = UserRepository(db_session)
        
        initial_count = await repo.count()
        
        # Create a user
        email = Email("counttest@example.com")
        password = Password("TestPassword123!")
        user = User(
            id=None,
            email=email.value,
            password_hash=password.hash(),
            role=UserRole.FREE,
        )
        await repo.create(user)
        
        new_count = await repo.count()
        
        assert new_count == initial_count + 1

