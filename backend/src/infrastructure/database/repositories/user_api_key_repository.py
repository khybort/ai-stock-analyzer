"""User API key repository implementation"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.domain.entities.user_api_key import UserAPIKey, LLMProvider
from src.infrastructure.database.models.user_api_key import UserAPIKeyModel
from cryptography.fernet import Fernet
import base64
import os


class UserAPIKeyRepository:
    """User API key repository"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
        # In production, use a proper key management system
        self._cipher_key = os.getenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
        self._cipher = Fernet(self._cipher_key.encode())
    
    def _encrypt(self, value: str) -> str:
        """Encrypt API key"""
        return self._cipher.encrypt(value.encode()).decode()
    
    def _decrypt(self, encrypted: str) -> str:
        """Decrypt API key"""
        return self._cipher.decrypt(encrypted.encode()).decode()
    
    async def create(self, api_key: UserAPIKey) -> UserAPIKey:
        """Create a new API key"""
        encrypted_key = self._encrypt(api_key.api_key)
        
        api_key_model = UserAPIKeyModel(
            user_id=api_key.user_id,
            provider=api_key.provider,
            api_key=encrypted_key,
            is_active=api_key.is_active,
        )
        self._session.add(api_key_model)
        await self._session.commit()
        await self._session.refresh(api_key_model)
        return self._to_entity(api_key_model)
    
    async def get_by_id(self, key_id: int) -> Optional[UserAPIKey]:
        """Get API key by ID"""
        result = await self._session.execute(
            select(UserAPIKeyModel).where(UserAPIKeyModel.id == key_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def get_by_user_and_provider(
        self,
        user_id: int,
        provider: LLMProvider,
    ) -> Optional[UserAPIKey]:
        """Get active API key for user and provider"""
        result = await self._session.execute(
            select(UserAPIKeyModel).where(
                UserAPIKeyModel.user_id == user_id,
                UserAPIKeyModel.provider == provider,
                UserAPIKeyModel.is_active == True,
            )
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def get_all_by_user(self, user_id: int) -> List[UserAPIKey]:
        """Get all API keys for user"""
        result = await self._session.execute(
            select(UserAPIKeyModel).where(UserAPIKeyModel.user_id == user_id)
        )
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]
    
    async def update(self, api_key: UserAPIKey) -> UserAPIKey:
        """Update API key"""
        result = await self._session.execute(
            select(UserAPIKeyModel).where(UserAPIKeyModel.id == api_key.id)
        )
        model = result.scalar_one()
        
        if api_key.api_key != model.api_key:  # Key changed
            model.api_key = self._encrypt(api_key.api_key)
        model.is_active = api_key.is_active
        
        await self._session.commit()
        await self._session.refresh(model)
        return self._to_entity(model)
    
    async def delete(self, key_id: int) -> bool:
        """Delete API key"""
        result = await self._session.execute(
            select(UserAPIKeyModel).where(UserAPIKeyModel.id == key_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        
        await self._session.delete(model)
        await self._session.commit()
        return True
    
    def _to_entity(self, model: Optional[UserAPIKeyModel]) -> Optional[UserAPIKey]:
        """Convert model to entity"""
        if not model:
            return None
        
        return UserAPIKey(
            id=model.id,
            user_id=model.user_id,
            provider=model.provider,
            api_key=self._decrypt(model.api_key),  # Decrypt when loading
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

