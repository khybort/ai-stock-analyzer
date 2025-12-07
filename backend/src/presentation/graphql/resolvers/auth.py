"""
GraphQL Auth Resolvers
"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from strawberry.types import Info
import strawberry

from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.user_repository import UserRepository
from src.domain.entities.user import User, UserRole
from src.domain.value_objects.email import Email
from src.domain.value_objects.password import Password
from src.presentation.middleware.auth import create_access_token, create_refresh_token
from src.config import settings
from src.presentation.graphql.types.user import UserType, UserRoleEnum
from src.presentation.graphql.types.auth import TokenResponse
from src.presentation.graphql.inputs.auth import RegisterInput, LoginInput, RefreshTokenInput
from jose import JWTError, jwt


@strawberry.type
class TokenResponse:
    """Token response type"""
    access_token: str
    refresh_token: str
    expires_in: int


@strawberry.type
class AuthResolver:
    """Auth GraphQL resolver"""
    
    @strawberry.mutation
    async def register(self, input: RegisterInput, info: Info) -> UserType:
        """Register a new user"""
        if input.password != input.confirm_password:
            raise ValueError("Passwords do not match")
        
        db: AsyncSession = info.context["db"]
        user_repo = UserRepository(db)
        email_obj = Email(input.email)
        
        # Check if user exists
        if await user_repo.exists(email_obj):
            raise ValueError("Email already registered")
        
        # Create user
        password_obj = Password(input.password)
        user = User(
            id=None,
            email=email_obj.value,
            password_hash=password_obj.hashed_value,
            role=UserRole.FREE,
        )
        
        created_user = await user_repo.create(user)
        
        return UserType(
            id=created_user.id,
            email=created_user.email,
            role=UserRoleEnum(created_user.role.value),
            created_at=created_user.created_at,
            updated_at=created_user.updated_at,
        )
    
    @strawberry.mutation
    async def login(self, input: LoginInput, info: Info) -> TokenResponse:
        """Login user"""
        db: AsyncSession = info.context["db"]
        user_repo = UserRepository(db)
        email_obj = Email(input.email)
        
        user = await user_repo.get_by_email(email_obj)
        if not user:
            raise ValueError("Invalid email or password")
        
        # Verify password
        password_obj = Password(user.password_hash, is_hashed=True)
        if not password_obj.verify(input.password):
            raise ValueError("Invalid email or password")
        
        # Create tokens
        access_token = create_access_token(
            data={"sub": user.id, "role": user.role.value},
        )
        refresh_token = create_refresh_token(
            data={"sub": user.id, "role": user.role.value},
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
    
    @strawberry.mutation
    async def refresh_token(self, input: RefreshTokenInput) -> TokenResponse:
        """Refresh access token"""
        try:
            payload = jwt.decode(
                input.refresh_token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
            )
            
            if payload.get("type") != "refresh":
                raise ValueError("Invalid token type")
            
            user_id: int = payload.get("sub")
            role: str = payload.get("role", "free")
            
            if user_id is None:
                raise ValueError("Invalid token")
            
            # Create new tokens
            access_token = create_access_token(
                data={"sub": user_id, "role": role},
            )
            refresh_token = create_refresh_token(
                data={"sub": user_id, "role": role},
            )
            
            return TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            )
        except JWTError:
            raise ValueError("Invalid refresh token")
    
    @strawberry.field
    async def me(self, info: Info) -> Optional[UserType]:
        """Get current user"""
        current_user = info.context.get("current_user")
        if not current_user:
            return None
        
        db: AsyncSession = info.context["db"]
        user_repo = UserRepository(db)
        user = await user_repo.get_by_id(current_user["user_id"])
        
        if not user:
            return None
        
        return UserType(
            id=user.id,
            email=user.email,
            role=UserRoleEnum(user.role.value),
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

