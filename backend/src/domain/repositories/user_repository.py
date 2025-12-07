"""User repository interface"""
from abc import ABC, abstractmethod
from typing import Optional, List
from src.domain.entities.user import User, UserRole
from src.domain.value_objects.email import Email


class IUserRepository(ABC):
    """User repository interface"""
    
    @abstractmethod
    async def create(self, user: User) -> User:
        """Create a new user"""
        pass
    
    @abstractmethod
    async def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        pass
    
    @abstractmethod
    async def get_by_email(self, email: Email) -> Optional[User]:
        """Get user by email"""
        pass
    
    @abstractmethod
    async def update(self, user: User) -> User:
        """Update user"""
        pass
    
    @abstractmethod
    async def delete(self, user_id: int) -> bool:
        """Delete user"""
        pass
    
    @abstractmethod
    async def get_by_role(self, role: UserRole) -> List[User]:
        """Get all users with specific role"""
        pass
    
    @abstractmethod
    async def exists(self, email: Email) -> bool:
        """Check if user exists"""
        pass
    
    @abstractmethod
    async def get_all(self, limit: int = 100, offset: int = 0) -> List[User]:
        """Get all users with pagination"""
        pass
    
    @abstractmethod
    async def count(self) -> int:
        """Get total user count"""
        pass

