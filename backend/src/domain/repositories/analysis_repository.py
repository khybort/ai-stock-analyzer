"""Analysis repository interface"""
from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime
from src.domain.entities.analysis import Analysis, AnalysisType, AnalysisStatus


class IAnalysisRepository(ABC):
    """Analysis repository interface"""
    
    @abstractmethod
    async def create(self, analysis: Analysis) -> Analysis:
        """Create a new analysis"""
        pass
    
    @abstractmethod
    async def get_by_id(self, analysis_id: int) -> Optional[Analysis]:
        """Get analysis by ID"""
        pass
    
    @abstractmethod
    async def get_by_stock_id(
        self,
        stock_id: int,
        limit: int = 10,
        offset: int = 0,
    ) -> List[Analysis]:
        """Get analyses for a stock"""
        pass
    
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        offset: int = 0,
    ) -> List[Analysis]:
        """Get analyses for a user"""
        pass
    
    @abstractmethod
    async def get_by_status(
        self,
        status: AnalysisStatus,
        limit: int = 100,
    ) -> List[Analysis]:
        """Get analyses by status"""
        pass
    
    @abstractmethod
    async def get_by_type(
        self,
        analysis_type: AnalysisType,
        stock_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Analysis]:
        """Get analyses by type"""
        pass
    
    @abstractmethod
    async def update(self, analysis: Analysis) -> Analysis:
        """Update analysis"""
        pass
    
    @abstractmethod
    async def get_latest_by_stock(
        self,
        stock_id: int,
        analysis_type: Optional[AnalysisType] = None,
    ) -> Optional[Analysis]:
        """Get latest analysis for stock"""
        pass
    
    @abstractmethod
    async def count_by_user(
        self,
        user_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> int:
        """Count analyses for user in date range"""
        pass

