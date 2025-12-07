"""User entity"""
from datetime import datetime
from typing import Optional
from enum import Enum


class UserRole(str, Enum):
    """User roles"""
    ADMIN = "admin"
    PREMIUM = "premium"
    FREE = "free"


class User:
    """User domain entity"""
    
    def __init__(
        self,
        id: Optional[int],
        email: str,
        password_hash: str,
        role: UserRole = UserRole.FREE,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        self.id = id
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def is_admin(self) -> bool:
        """Check if user is admin"""
        return self.role == UserRole.ADMIN
    
    def is_premium(self) -> bool:
        """Check if user is premium"""
        return self.role in [UserRole.ADMIN, UserRole.PREMIUM]
    
    def can_create_unlimited_analyses(self) -> bool:
        """Check if user can create unlimited analyses"""
        return self.is_premium()
    
    def update_role(self, new_role: UserRole) -> None:
        """Update user role"""
        self.role = new_role
        self.updated_at = datetime.utcnow()

