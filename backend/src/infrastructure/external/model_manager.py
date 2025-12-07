"""Model management service for our own LLM models"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from src.domain.entities.llm_model import LLMModel, ModelStatus, ModelType
from src.infrastructure.database.repositories.llm_model_repository import LLMModelRepository
import subprocess
import os
import logging

logger = logging.getLogger(__name__)


class ModelManager:
    """Manages our own LLM models (training, deployment, updates)"""
    
    def __init__(self, repository: LLMModelRepository):
        self._repository = repository
    
    async def create_model(
        self,
        name: str,
        model_type: ModelType,
        version: str,
        model_path: str,
        training_data_path: Optional[str] = None,
    ) -> LLMModel:
        """Create a new model entry"""
        model = LLMModel(
            id=None,
            name=name,
            model_type=model_type,
            version=version,
            model_path=model_path,
            status=ModelStatus.TRAINING,
            training_data_path=training_data_path,
        )
        return await self._repository.create(model)
    
    async def start_training(
        self,
        model_id: int,
        training_config: Dict[str, Any],
    ) -> bool:
        """Start model training"""
        model = await self._repository.get_by_id(model_id)
        if not model:
            raise ValueError(f"Model {model_id} not found")
        
        if model.status != ModelStatus.TRAINING:
            raise ValueError(f"Model {model_id} is not in training status")
        
        # TODO: Implement actual training logic
        # This would typically call a training script or service
        logger.info(f"Starting training for model {model_id} with config {training_config}")
        
        # Example: Call training script
        # subprocess.Popen([
        #     "python", "scripts/train_model.py",
        #     "--model_id", str(model_id),
        #     "--config", json.dumps(training_config),
        # ])
        
        return True
    
    async def deploy_model(self, model_id: int) -> bool:
        """Deploy model to Ollama"""
        model = await self._repository.get_by_id(model_id)
        if not model:
            raise ValueError(f"Model {model_id} not found")
        
        if model.status != ModelStatus.READY:
            raise ValueError(f"Model {model_id} is not ready for deployment")
        
        try:
            # Deploy to Ollama
            # This would typically copy the model to Ollama's model directory
            # or use Ollama's import API
            
            # Example: Import model to Ollama
            # subprocess.run([
            #     "ollama", "import",
            #     model.model_path,
            #     f"{model.name}:{model.version}",
            # ])
            
            model.deploy()
            await self._repository.update(model)
            
            logger.info(f"Model {model_id} deployed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to deploy model {model_id}: {e}")
            return False
    
    async def update_model(
        self,
        model_id: int,
        new_version: str,
        new_model_path: str,
    ) -> LLMModel:
        """Update model with new version"""
        model = await self._repository.get_by_id(model_id)
        if not model:
            raise ValueError(f"Model {model_id} not found")
        
        # Archive old version
        model.archive()
        await self._repository.update(model)
        
        # Create new version
        new_model = LLMModel(
            id=None,
            name=model.name,
            model_type=model.model_type,
            version=new_version,
            model_path=new_model_path,
            status=ModelStatus.TRAINING,
            metadata=model.metadata.copy(),
        )
        
        return await self._repository.create(new_model)
    
    async def get_active_models(self) -> List[LLMModel]:
        """Get all active (deployed) models"""
        return await self._repository.get_by_status(ModelStatus.DEPLOYED)
    
    async def get_model_by_name(self, name: str) -> Optional[LLMModel]:
        """Get model by name"""
        return await self._repository.get_by_name(name)

