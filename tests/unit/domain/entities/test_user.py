"""Unit tests for User entity"""
import pytest
from datetime import datetime
from src.domain.entities.user import User, UserRole
from src.domain.value_objects.email import Email
from src.domain.value_objects.password import Password


class TestUser:
    """Test User entity"""
    
    def test_user_creation(self):
        """Test user creation"""
        email = Email("test@example.com")
        password = Password("TestPassword123!")
        
        user = User(
            id=1,
            email=email.value,
            password_hash=password.hash(),
            role=UserRole.FREE,
        )
        
        assert user.id == 1
        assert user.email == "test@example.com"
        assert user.role == UserRole.FREE
        assert isinstance(user.created_at, datetime)
        assert isinstance(user.updated_at, datetime)
    
    def test_user_is_admin(self):
        """Test is_admin method"""
        admin_user = User(
            id=1,
            email="admin@example.com",
            password_hash="hash",
            role=UserRole.ADMIN,
        )
        
        free_user = User(
            id=2,
            email="user@example.com",
            password_hash="hash",
            role=UserRole.FREE,
        )
        
        assert admin_user.is_admin() is True
        assert free_user.is_admin() is False
    
    def test_user_is_premium(self):
        """Test is_premium method"""
        admin_user = User(
            id=1,
            email="admin@example.com",
            password_hash="hash",
            role=UserRole.ADMIN,
        )
        
        premium_user = User(
            id=2,
            email="premium@example.com",
            password_hash="hash",
            role=UserRole.PREMIUM,
        )
        
        free_user = User(
            id=3,
            email="user@example.com",
            password_hash="hash",
            role=UserRole.FREE,
        )
        
        assert admin_user.is_premium() is True
        assert premium_user.is_premium() is True
        assert free_user.is_premium() is False
    
    def test_user_can_create_unlimited_analyses(self):
        """Test can_create_unlimited_analyses method"""
        admin_user = User(
            id=1,
            email="admin@example.com",
            password_hash="hash",
            role=UserRole.ADMIN,
        )
        
        premium_user = User(
            id=2,
            email="premium@example.com",
            password_hash="hash",
            role=UserRole.PREMIUM,
        )
        
        free_user = User(
            id=3,
            email="user@example.com",
            password_hash="hash",
            role=UserRole.FREE,
        )
        
        assert admin_user.can_create_unlimited_analyses() is True
        assert premium_user.can_create_unlimited_analyses() is True
        assert free_user.can_create_unlimited_analyses() is False
    
    def test_user_update_role(self):
        """Test update_role method"""
        user = User(
            id=1,
            email="user@example.com",
            password_hash="hash",
            role=UserRole.FREE,
        )
        
        original_updated_at = user.updated_at
        
        # Wait a bit to ensure timestamp changes
        import time
        time.sleep(0.01)
        
        user.update_role(UserRole.PREMIUM)
        
        assert user.role == UserRole.PREMIUM
        assert user.updated_at > original_updated_at

