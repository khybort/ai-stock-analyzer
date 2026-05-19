"""Authentication DTOs"""
from typing import TYPE_CHECKING, Optional

from pydantic import BaseModel, EmailStr, Field

if TYPE_CHECKING:
    from .auth import UserResponse


class RegisterRequest(BaseModel):
    """User registration request"""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str


class LoginRequest(BaseModel):
    """User login request"""

    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """User response"""

    id: int
    email: str
    role: str

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Token response"""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Optional[UserResponse] = None


class RefreshTokenRequest(BaseModel):
    """Refresh token request"""

    refresh_token: str
