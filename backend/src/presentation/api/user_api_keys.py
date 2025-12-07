"""User API key management endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.domain.entities.user_api_key import UserAPIKey, LLMProvider
from src.application.dtos.llm import (
    CreateAPIKeyRequest,
    UpdateAPIKeyRequest,
    APIKeyResponse,
)
from src.presentation.middleware.auth import get_current_user

router = APIRouter()


@router.post("/api-keys", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    request: CreateAPIKeyRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new API key for user"""
    user_id = current_user["user_id"]
    repo = UserAPIKeyRepository(db)
    
    # Check if key already exists for this provider
    existing = await repo.get_by_user_and_provider(
        user_id=user_id,
        provider=LLMProvider(request.provider),
    )
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"API key already exists for provider {request.provider}",
        )
    
    # For local provider, no API key needed
    api_key_value = request.api_key if request.provider != "local" else "local"
    
    api_key = UserAPIKey(
        id=None,
        user_id=user_id,
        provider=LLMProvider(request.provider),
        api_key=api_key_value,
        is_active=True,
    )
    
    created = await repo.create(api_key)
    
    return APIKeyResponse(
        id=created.id,
        user_id=created.user_id,
        provider=created.provider.value,
        is_active=created.is_active,
        model_name=request.model_name,
    )


@router.get("/api-keys", response_model=list[APIKeyResponse])
async def get_user_api_keys(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all API keys for current user"""
    user_id = current_user["user_id"]
    repo = UserAPIKeyRepository(db)
    
    keys = await repo.get_all_by_user(user_id)
    
    return [
        APIKeyResponse(
            id=key.id,
            user_id=key.user_id,
            provider=key.provider.value,
            is_active=key.is_active,
        )
        for key in keys
    ]


@router.put("/api-keys/{key_id}", response_model=APIKeyResponse)
async def update_api_key(
    key_id: int,
    request: UpdateAPIKeyRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update API key"""
    user_id = current_user["user_id"]
    repo = UserAPIKeyRepository(db)
    
    api_key = await repo.get_by_id(key_id)
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found",
        )
    
    if api_key.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this API key",
        )
    
    if request.api_key:
        api_key.update_key(request.api_key)
    
    if request.is_active is not None:
        if request.is_active:
            api_key.activate()
        else:
            api_key.deactivate()
    
    updated = await repo.update(api_key)
    
    return APIKeyResponse(
        id=updated.id,
        user_id=updated.user_id,
        provider=updated.provider.value,
        is_active=updated.is_active,
    )


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    key_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete API key"""
    user_id = current_user["user_id"]
    repo = UserAPIKeyRepository(db)
    
    api_key = await repo.get_by_id(key_id)
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found",
        )
    
    if api_key.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this API key",
        )
    
    await repo.delete(key_id)

