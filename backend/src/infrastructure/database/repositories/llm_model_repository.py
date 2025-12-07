"""LLM model repository implementation"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.domain.entities.llm_model import LLMModel, ModelStatus, ModelType
from src.infrastructure.database.models.llm_model import LLMModelModel


class LLMModelRepository:
    """LLM model repository"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, model: LLMModel) -> LLMModel:
        """Create a new model"""
        model_model = LLMModelModel(
            name=model.name,
            model_type=model.model_type,
            version=model.version,
            model_path=model.model_path,
            status=model.status,
            metadata=model.metadata,
            training_data_path=model.training_data_path,
        )
        self._session.add(model_model)
        await self._session.commit()
        await self._session.refresh(model_model)
        return self._to_entity(model_model)
    
    async def get_by_id(self, model_id: int) -> Optional[LLMModel]:
        """Get model by ID"""
        result = await self._session.execute(
            select(LLMModelModel).where(LLMModelModel.id == model_id)
        )
        model_model = result.scalar_one_or_none()
        return self._to_entity(model_model) if model_model else None
    
    async def get_by_name(self, name: str) -> Optional[LLMModel]:
        """Get model by name"""
        result = await self._session.execute(
            select(LLMModelModel)
            .where(LLMModelModel.name == name)
            .order_by(LLMModelModel.created_at.desc())
            .limit(1)
        )
        model_model = result.scalar_one_or_none()
        return self._to_entity(model_model) if model_model else None
    
    async def get_by_status(self, status: ModelStatus) -> List[LLMModel]:
        """Get models by status"""
        result = await self._session.execute(
            select(LLMModelModel).where(LLMModelModel.status == status)
        )
        model_models = result.scalars().all()
        return [self._to_entity(model) for model in model_models]
    
    async def update(self, model: LLMModel) -> LLMModel:
        """Update model"""
        result = await self._session.execute(
            select(LLMModelModel).where(LLMModelModel.id == model.id)
        )
        model_model = result.scalar_one()
        
        model_model.status = model.status
        model_model.metadata = model.metadata
        model_model.model_path = model.model_path
        
        await self._session.commit()
        await self._session.refresh(model_model)
        return self._to_entity(model_model)
    
    @staticmethod
    def _to_entity(model_model: Optional[LLMModelModel]) -> Optional[LLMModel]:
        """Convert model to entity"""
        if not model_model:
            return None
        
        return LLMModel(
            id=model_model.id,
            name=model_model.name,
            model_type=model_model.model_type,
            version=model_model.version,
            model_path=model_model.model_path,
            status=model_model.status,
            metadata=model_model.metadata or {},
            training_data_path=model_model.training_data_path,
            created_at=model_model.created_at,
            updated_at=model_model.updated_at,
        )

