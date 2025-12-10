"""User API key management endpoints"""
from typing import Optional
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
from src.infrastructure.external.gemini_client import GeminiClient
from pydantic import BaseModel

router = APIRouter()


class GeminiModelInfo(BaseModel):
    """Gemini model information"""
    name: str
    display_name: str
    description: str
    supported_methods: list[str]
    input_token_limit: Optional[int] = None
    output_token_limit: Optional[int] = None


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
    
    # For Gemini, if no model_name provided, fetch available models and use default
    model_name = request.model_name
    if request.provider == "gemini" and not model_name:
        try:
            # Try to get available models to set a default
            models = GeminiClient.list_available_models(api_key_value)
            if models:
                # Use flash as default (fastest)
                flash_model = next((m for m in models if "flash" in m["name"].lower()), None)
                model_name = flash_model["name"] if flash_model else models[0]["name"]
        except:
            # Fallback to default
            model_name = "gemini-1.5-flash"
    
    api_key = UserAPIKey(
        id=None,
        user_id=user_id,
        provider=LLMProvider(request.provider),
        api_key=api_key_value,
        is_active=True,
        model_name=model_name,
    )
    
    created = await repo.create(api_key)
    
    return APIKeyResponse(
        id=created.id,
        user_id=created.user_id,
        provider=created.provider.value,
        is_active=created.is_active,
        model_name=created.model_name,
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
            model_name=key.model_name,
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
    
    if request.model_name is not None:
        api_key.model_name = request.model_name
    
    updated = await repo.update(api_key)
    
    return APIKeyResponse(
        id=updated.id,
        user_id=updated.user_id,
        provider=updated.provider.value,
        is_active=updated.is_active,
        model_name=updated.model_name,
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


@router.get("/api-keys/gemini/models", response_model=list[GeminiModelInfo])
async def get_gemini_models(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get available Gemini models dynamically from Google API
    
    Requires a valid Gemini API key to be configured.
    Returns list of all available models that support generateContent.
    """
    user_id = current_user["user_id"]
    repo = UserAPIKeyRepository(db)
    
    # Get user's Gemini API key
    gemini_key = await repo.get_by_user_and_provider(
        user_id=user_id,
        provider=LLMProvider.GEMINI,
    )
    
    if not gemini_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gemini API key not found. Please add a Gemini API key first.",
        )
    
    try:
        # Decrypt API key (repository handles this)
        models = GeminiClient.list_available_models(gemini_key.api_key)
        return [GeminiModelInfo(**model) for model in models]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch Gemini models: {str(e)}",
        )

