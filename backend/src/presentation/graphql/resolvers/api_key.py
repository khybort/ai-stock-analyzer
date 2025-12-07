"""
GraphQL API Key Resolvers
"""
from typing import List
from strawberry.types import Info
import strawberry

from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.domain.entities.user_api_key import UserAPIKey, LLMProvider
from src.presentation.graphql.types.api_key import APIKeyType, LLMProviderEnum
from src.presentation.graphql.inputs.api_key import CreateAPIKeyInput, UpdateAPIKeyInput
from src.presentation.graphql.middleware.auth import authenticate_graphql_request


@strawberry.type
class APIKeyResolver:
    """API Key GraphQL resolver"""
    
    @strawberry.field
    async def get_api_keys(
        self,
        info: Info = None,
    ) -> List[APIKeyType]:
        """Get all API keys for current user"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = UserAPIKeyRepository(db)
        
        keys = await repo.get_all_by_user(user_id)
        
        return [
            APIKeyType(
                id=key.id,
                user_id=key.user_id,
                provider=LLMProviderEnum(key.provider.value),
                model_name=getattr(key, 'model_name', None),
                is_active=key.is_active,
                created_at=key.created_at,
                updated_at=getattr(key, 'updated_at', None),
            )
            for key in keys
        ]
    
    @strawberry.mutation
    async def create_api_key(
        self,
        input: CreateAPIKeyInput,
        info: Info = None,
    ) -> APIKeyType:
        """Create a new API key"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = UserAPIKeyRepository(db)
        
        # Check if key already exists for this provider
        existing = await repo.get_by_user_and_provider(
            user_id=user_id,
            provider=LLMProvider(input.provider),
        )
        
        if existing:
            raise ValueError(f"API key already exists for provider {input.provider}")
        
        # For local provider, no API key needed
        api_key_value = input.api_key if input.provider != "local" else "local"
        
        api_key = UserAPIKey(
            id=None,
            user_id=user_id,
            provider=LLMProvider(input.provider),
            api_key=api_key_value,
            is_active=True,
        )
        
        created = await repo.create(api_key)
        
        return APIKeyType(
            id=created.id,
            user_id=created.user_id,
            provider=LLMProviderEnum(created.provider.value),
            model_name=input.model_name,
            is_active=created.is_active,
            created_at=created.created_at,
            updated_at=getattr(created, 'updated_at', None),
        )
    
    @strawberry.mutation
    async def update_api_key(
        self,
        id: int,
        input: UpdateAPIKeyInput,
        info: Info = None,
    ) -> APIKeyType:
        """Update API key"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = UserAPIKeyRepository(db)
        
        api_key = await repo.get_by_id(id)
        if not api_key:
            raise ValueError("API key not found")
        
        if api_key.user_id != user_id:
            raise ValueError("Not authorized to update this API key")
        
        if input.api_key:
            api_key.update_key(input.api_key)
        
        if input.is_active is not None:
            if input.is_active:
                api_key.activate()
            else:
                api_key.deactivate()
        
        updated = await repo.update(api_key)
        
        return APIKeyType(
            id=updated.id,
            user_id=updated.user_id,
            provider=LLMProviderEnum(updated.provider.value),
            model_name=getattr(updated, 'model_name', None),
            is_active=updated.is_active,
            created_at=updated.created_at,
            updated_at=getattr(updated, 'updated_at', None),
        )
    
    @strawberry.mutation
    async def delete_api_key(
        self,
        id: int,
        info: Info = None,
    ) -> bool:
        """Delete API key"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = UserAPIKeyRepository(db)
        
        api_key = await repo.get_by_id(id)
        if not api_key:
            raise ValueError("API key not found")
        
        if api_key.user_id != user_id:
            raise ValueError("Not authorized to delete this API key")
        
        await repo.delete(id)
        return True

