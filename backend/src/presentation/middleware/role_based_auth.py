"""Role-based authorization middleware and dependencies"""
from typing import List, Optional
from fastapi import Depends, HTTPException, status
from src.presentation.middleware.auth import get_current_user
from src.domain.entities.user import UserRole
import logging

logger = logging.getLogger(__name__)


def require_role(allowed_roles: List[UserRole]):
    """
    Dependency factory for role-based authorization
    
    Usage:
        @router.get("/admin")
        async def admin_endpoint(
            current_user: dict = Depends(require_role([UserRole.ADMIN]))
        ):
            ...
    """
    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = current_user.get("role")
        
        if not user_role:
            logger.warning(f"User {current_user.get('user_id')} has no role assigned")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. No role assigned.",
            )
        
        # Convert string to UserRole enum if needed
        if isinstance(user_role, str):
            try:
                user_role = UserRole[user_role.upper()]
            except KeyError:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Invalid role: {user_role}",
                )
        
        if user_role not in allowed_roles:
            logger.warning(
                f"User {current_user.get('user_id')} with role {user_role} "
                f"attempted to access endpoint requiring {allowed_roles}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {[r.value for r in allowed_roles]}",
            )
        
        return current_user
    
    return role_checker


def require_admin(current_user: dict = Depends(require_role([UserRole.ADMIN]))) -> dict:
    """Shortcut for admin-only endpoints"""
    return current_user


def require_premium(current_user: dict = Depends(require_role([UserRole.PREMIUM, UserRole.ADMIN]))) -> dict:
    """Shortcut for premium or admin endpoints"""
    return current_user


def require_authenticated(current_user: dict = Depends(get_current_user)) -> dict:
    """Require any authenticated user (no specific role)"""
    return current_user


class RoleChecker:
    """Class-based role checker for more complex scenarios"""
    
    def __init__(self, allowed_roles: List[UserRole]):
        self.allowed_roles = allowed_roles
    
    async def __call__(self, current_user: dict = Depends(get_current_user)) -> dict:
        user_role = current_user.get("role")
        
        if not user_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. No role assigned.",
            )
        
        if isinstance(user_role, str):
            try:
                user_role = UserRole[user_role.upper()]
            except KeyError:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Invalid role: {user_role}",
                )
        
        if user_role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {[r.value for r in self.allowed_roles]}",
            )
        
        return current_user

