"""User API key repository implementation"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from src.domain.entities.user_api_key import UserAPIKey, LLMProvider
from src.infrastructure.database.models.user_api_key import UserAPIKeyModel
from cryptography.fernet import Fernet, InvalidToken
import os
import logging

logger = logging.getLogger(__name__)


class UserAPIKeyRepository:
    """User API key repository"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
        # Use consistent encryption key from environment
        # Generate a stable key if not provided (for development only)
        key = os.getenv("ENCRYPTION_KEY")
        if not key:
            # Use a stable default key for development (32 url-safe base64 bytes)
            key = "VkpFX0VOQ1JZUFRJT05fS0VZXzEyMzQ1Njc4OTA="
            logger.warning("Using default encryption key. Set ENCRYPTION_KEY in production!")
        
        # Ensure key is valid Fernet key (32 url-safe base64-encoded bytes)
        try:
            self._cipher = Fernet(key.encode())
        except Exception:
            # Generate a valid key from the provided key
            import hashlib
            import base64
            key_hash = hashlib.sha256(key.encode()).digest()
            valid_key = base64.urlsafe_b64encode(key_hash)
            self._cipher = Fernet(valid_key)
    
    def _encrypt(self, value: str) -> str:
        """Encrypt API key"""
        return self._cipher.encrypt(value.encode()).decode()
    
    def _decrypt(self, encrypted: str) -> Optional[str]:
        """Decrypt API key - returns None if decryption fails"""
        try:
            return self._cipher.decrypt(encrypted.encode()).decode()
        except InvalidToken:
            logger.warning("Failed to decrypt API key - possibly encrypted with different key")
            return None
        except Exception as e:
            logger.error(f"Decrypt error: {e}")
            return None
    
    async def create(self, api_key: UserAPIKey) -> UserAPIKey:
        """Create a new API key"""
        encrypted_key = self._encrypt(api_key.api_key)
        
        api_key_model = UserAPIKeyModel(
            user_id=api_key.user_id,
            provider=api_key.provider,
            api_key=encrypted_key,
            is_active=api_key.is_active,
            model_name=api_key.model_name,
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
        entity = self._to_entity(model) if model else None
        
        # If decryption failed, delete the corrupted record
        if model and entity is None:
            await self._delete_model(model)
        
        return entity
    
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
        entity = self._to_entity(model) if model else None
        
        # If decryption failed, delete the corrupted record
        if model and entity is None:
            await self._delete_model(model)
        
        return entity
    
    async def get_all_by_user(self, user_id: int) -> List[UserAPIKey]:
        """Get all API keys for user"""
        result = await self._session.execute(
            select(UserAPIKeyModel).where(UserAPIKeyModel.user_id == user_id)
        )
        models = result.scalars().all()
        
        entities = []
        for model in models:
            entity = self._to_entity(model)
            if entity:
                entities.append(entity)
            else:
                # Delete corrupted record
                await self._delete_model(model)
        
        return entities
    
    async def update(self, api_key: UserAPIKey) -> UserAPIKey:
        """Update API key"""
        result = await self._session.execute(
            select(UserAPIKeyModel).where(UserAPIKeyModel.id == api_key.id)
        )
        model = result.scalar_one()
        
        # Always re-encrypt the key
        model.api_key = self._encrypt(api_key.api_key)
        model.is_active = api_key.is_active
        if api_key.model_name is not None:
            model.model_name = api_key.model_name
        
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
        
        await self._delete_model(model)
        return True
    
    async def _delete_model(self, model: UserAPIKeyModel) -> None:
        """Delete a model instance"""
        await self._session.delete(model)
        await self._session.commit()
    
    def _to_entity(self, model: Optional[UserAPIKeyModel]) -> Optional[UserAPIKey]:
        """Convert model to entity"""
        if not model:
            return None
        
        decrypted_key = self._decrypt(model.api_key)
        if decrypted_key is None:
            # Decryption failed - return None to signal corrupted record
            return None
        
        return UserAPIKey(
            id=model.id,
            user_id=model.user_id,
            provider=model.provider,
            api_key=decrypted_key,
            is_active=model.is_active,
            model_name=model.model_name,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
