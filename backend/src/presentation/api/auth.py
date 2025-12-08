"""Authentication endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Form
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.user_repository import UserRepository
from src.domain.entities.user import User, UserRole
from src.domain.value_objects.email import Email
from src.domain.value_objects.password import Password
from src.application.dtos.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    UserResponse,
)
from src.presentation.middleware.auth import create_access_token, create_refresh_token, get_current_user
from src.config import settings
from typing import Optional

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Register a new user"""
    if request.password != request.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match",
        )
    
    user_repo = UserRepository(db)
    email_obj = Email(request.email)
    
    # Check if user exists
    if await user_repo.exists(email_obj):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Create user
    password_obj = Password(request.password)
    user = User(
        id=None,
        email=email_obj.value,
        password_hash=password_obj.hashed_value,
        role=UserRole.FREE,
    )
    
    created_user = await user_repo.create(user)
    
    # Trigger user onboarding in background
    try:
        from src.infrastructure.scheduler.tasks import user_onboarding
        user_onboarding.delay(created_user.id)
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"User onboarding trigger failed: {e}")
    
    return UserResponse(
        id=created_user.id,
        email=created_user.email,
        role=created_user.role.value,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    username: Optional[str] = Form(None),
    password: Optional[str] = Form(None),
    request: Optional[LoginRequest] = None,
    db: AsyncSession = Depends(get_db),
):
    """Login user - supports both JSON and form-data"""
    # Handle form-data (multipart/form-data)
    if username and password:
        email = username
        pwd = password
    # Handle JSON
    elif request:
        email = request.email
        pwd = request.password
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required",
        )
    
    user_repo = UserRepository(db)
    email_obj = Email(email)
    
    user = await user_repo.get_by_email(email_obj)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    # Verify password
    password_obj = Password(user.password_hash, is_hashed=True)
    if not password_obj.verify(pwd):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    # Create tokens (sub must be string for JWT)
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value},
    )
    refresh_token = create_refresh_token(
        data={"sub": str(user.id), "role": user.role.value},
    )
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse(
            id=user.id,
            email=user.email,
            role=user.role.value,
        ),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest):
    """Refresh access token"""
    from jose import JWTError, jwt
    
    try:
        payload = jwt.decode(
            request.refresh_token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        
        user_id = payload.get("sub")
        role = payload.get("role", "free")
        
        # Create new tokens (sub must be string for JWT)
        access_token = create_access_token(
            data={"sub": str(user_id), "role": role},
        )
        refresh_token = create_refresh_token(
            data={"sub": str(user_id), "role": role},
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user information"""
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(current_user["user_id"])
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role.value,
    )

