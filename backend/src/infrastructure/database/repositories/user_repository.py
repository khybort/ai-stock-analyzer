"""User repository implementation"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from src.domain.entities.user import User, UserRole
from src.domain.repositories.user_repository import IUserRepository
from src.domain.value_objects.email import Email
from src.infrastructure.database.models.user import UserModel


class UserRepository(IUserRepository):
    """User repository implementation"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, user: User) -> User:
        """Create a new user"""
        user_model = UserModel(
            email=user.email,
            password_hash=user.password_hash,
            role=user.role,
        )
        self._session.add(user_model)
        await self._session.commit()
        await self._session.refresh(user_model)
        return self._to_entity(user_model)
    
    async def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        result = await self._session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        user_model = result.scalar_one_or_none()
        return self._to_entity(user_model) if user_model else None
    
    async def get_by_email(self, email: Email) -> Optional[User]:
        """Get user by email"""
        result = await self._session.execute(
            select(UserModel).where(UserModel.email == email.value)
        )
        user_model = result.scalar_one_or_none()
        return self._to_entity(user_model) if user_model else None
    
    async def update(self, user: User) -> User:
        """Update user"""
        result = await self._session.execute(
            select(UserModel).where(UserModel.id == user.id)
        )
        user_model = result.scalar_one()
        
        user_model.email = user.email
        user_model.password_hash = user.password_hash
        user_model.role = user.role
        user_model.updated_at = user.updated_at
        
        await self._session.commit()
        await self._session.refresh(user_model)
        return self._to_entity(user_model)
    
    async def delete(self, user_id: int) -> bool:
        """Delete user"""
        result = await self._session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        user_model = result.scalar_one_or_none()
        if not user_model:
            return False
        
        await self._session.delete(user_model)
        await self._session.commit()
        return True
    
    async def get_by_role(self, role: UserRole) -> List[User]:
        """Get all users with specific role"""
        result = await self._session.execute(
            select(UserModel).where(UserModel.role == role)
        )
        user_models = result.scalars().all()
        return [self._to_entity(model) for model in user_models]
    
    async def exists(self, email: Email) -> bool:
        """Check if user exists"""
        result = await self._session.execute(
            select(UserModel.id).where(UserModel.email == email.value)
        )
        return result.scalar_one_or_none() is not None
    
    async def get_all(self, limit: int = 100, offset: int = 0) -> List[User]:
        """Get all users with pagination"""
        result = await self._session.execute(
            select(UserModel)
            .order_by(UserModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        user_models = result.scalars().all()
        return [self._to_entity(model) for model in user_models]
    
    async def count(self) -> int:
        """Get total user count"""
        result = await self._session.execute(
            select(func.count(UserModel.id))
        )
        return result.scalar_one() or 0
    
    @staticmethod
    def _to_entity(user_model: Optional[UserModel]) -> Optional[User]:
        """Convert model to entity"""
        if not user_model:
            return None
        
        return User(
            id=user_model.id,
            email=user_model.email,
            password_hash=user_model.password_hash,
            role=user_model.role,
            created_at=user_model.created_at,
            updated_at=user_model.updated_at,
        )

