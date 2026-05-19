"""
GraphQL API Key Types
"""
from datetime import datetime
from enum import Enum
from typing import Optional

import strawberry


class LLMProviderEnum(str, Enum):
    """LLM provider enum"""

    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GEMINI = "gemini"


# Convert to Strawberry enum
LLMProviderEnum = strawberry.enum(LLMProviderEnum)


@strawberry.type
class APIKeyType:
    """API Key GraphQL type"""

    id: int
    user_id: int
    provider: LLMProviderEnum
    model_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    # Note: API key value is never exposed in GraphQL for security
