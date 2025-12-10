"""User API key entity"""
from datetime import datetime
from typing import Optional
from enum import Enum


class LLMProvider(str, Enum):
    """LLM provider types"""
    LOCAL = "local"  # Our own LLaMA model
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"


class UserAPIKey:
    """User API key domain entity"""
    
    def __init__(
        self,
        id: Optional[int],
        user_id: int,
        provider: LLMProvider,
        api_key: str,  # Encrypted
        is_active: bool = True,
        model_name: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        self.id = id
        self.user_id = user_id
        self.provider = provider
        self.api_key = api_key  # Should be encrypted
        self.is_active = is_active
        self.model_name = model_name
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def deactivate(self) -> None:
        """Deactivate API key"""
        self.is_active = False
        self.updated_at = datetime.utcnow()
    
    def activate(self) -> None:
        """Activate API key"""
        self.is_active = True
        self.updated_at = datetime.utcnow()
    
    def update_key(self, new_key: str) -> None:
        """Update API key"""
        self.api_key = new_key
        self.updated_at = datetime.utcnow()

