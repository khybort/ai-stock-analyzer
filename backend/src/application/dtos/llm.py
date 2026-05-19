"""LLM related DTOs"""
from typing import Optional

from pydantic import BaseModel, Field

from src.domain.entities.user_api_key import LLMProvider


class CreateAPIKeyRequest(BaseModel):
    """Create API key request"""

    provider: str = Field(..., pattern="^(local|openai|anthropic|gemini)$")
    api_key: str = Field(..., min_length=1)
    model_name: Optional[str] = None


class UpdateAPIKeyRequest(BaseModel):
    """Update API key request"""

    api_key: Optional[str] = None
    is_active: Optional[bool] = None
    model_name: Optional[str] = None


class APIKeyResponse(BaseModel):
    """API key response (without actual key)"""

    id: int
    user_id: int
    provider: str
    is_active: bool
    model_name: Optional[str] = None

    class Config:
        from_attributes = True


class CreateAnalysisWithProviderRequest(BaseModel):
    """Create analysis with specific provider - supports both stock_id and symbol"""

    stock_id: Optional[int] = None
    symbol: Optional[str] = Field(
        None, max_length=10, description="Stock symbol (alternative to stock_id)"
    )
    analysis_type: str = Field(..., pattern="^(technical|fundamental|sentiment|comprehensive)$")
    provider: Optional[str] = Field(None, pattern="^(local|openai|anthropic|gemini)$")
    model_name: Optional[str] = None
    custom_prompt: Optional[str] = Field(None, max_length=2000)
