"""LLM model entity for our own models"""
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class ModelStatus(str, Enum):
    """Model status"""
    TRAINING = "training"
    READY = "ready"
    DEPLOYED = "deployed"
    ARCHIVED = "archived"


class ModelType(str, Enum):
    """Model type"""
    LLAMA2 = "llama2"
    LLAMA3 = "llama3"
    MISTRAL = "mistral"
    CUSTOM = "custom"


class LLMModel:
    """Our own LLM model entity"""
    
    def __init__(
        self,
        id: Optional[int],
        name: str,
        model_type: ModelType,
        version: str,
        model_path: str,
        status: ModelStatus = ModelStatus.TRAINING,
        metadata: Optional[Dict[str, Any]] = None,
        training_data_path: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        self.id = id
        self.name = name
        self.model_type = model_type
        self.version = version
        self.model_path = model_path
        self.status = status
        self.metadata = metadata or {}
        self.training_data_path = training_data_path
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def deploy(self) -> None:
        """Deploy model"""
        if self.status != ModelStatus.READY:
            raise ValueError("Model must be ready before deployment")
        self.status = ModelStatus.DEPLOYED
        self.updated_at = datetime.utcnow()
    
    def archive(self) -> None:
        """Archive model"""
        self.status = ModelStatus.ARCHIVED
        self.updated_at = datetime.utcnow()
    
    def mark_ready(self) -> None:
        """Mark model as ready"""
        self.status = ModelStatus.READY
        self.updated_at = datetime.utcnow()
    
    def update_metadata(self, metadata: Dict[str, Any]) -> None:
        """Update model metadata"""
        self.metadata.update(metadata)
        self.updated_at = datetime.utcnow()

