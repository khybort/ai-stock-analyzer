"""Analysis entity"""
from datetime import datetime
from typing import Optional, Dict, Any
from decimal import Decimal
from enum import Enum


class AnalysisType(str, Enum):
    """Analysis types"""
    TECHNICAL = "technical"
    FUNDAMENTAL = "fundamental"
    SENTIMENT = "sentiment"
    COMPREHENSIVE = "comprehensive"


class AnalysisStatus(str, Enum):
    """Analysis status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class Analysis:
    """Analysis domain entity"""
    
    def __init__(
        self,
        id: Optional[int],
        stock_id: int,
        user_id: int,
        analysis_type: AnalysisType,
        prompt: str,
        result: Optional[Dict[str, Any]] = None,
        confidence: Optional[Decimal] = None,
        status: AnalysisStatus = AnalysisStatus.PENDING,
        created_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
    ):
        self.id = id
        self.stock_id = stock_id
        self.user_id = user_id
        self.analysis_type = analysis_type
        self.prompt = prompt
        self.result = result
        self.confidence = confidence
        self.status = status
        self.created_at = created_at or datetime.utcnow()
        self.completed_at = completed_at
    
    def mark_in_progress(self) -> None:
        """Mark analysis as in progress"""
        self.status = AnalysisStatus.IN_PROGRESS
    
    def complete(self, result: Dict[str, Any], confidence: Decimal) -> None:
        """Complete analysis with results"""
        self.result = result
        self.confidence = confidence
        self.status = AnalysisStatus.COMPLETED
        self.completed_at = datetime.utcnow()
    
    def fail(self) -> None:
        """Mark analysis as failed"""
        self.status = AnalysisStatus.FAILED
        self.completed_at = datetime.utcnow()
    
    def is_completed(self) -> bool:
        """Check if analysis is completed"""
        return self.status == AnalysisStatus.COMPLETED
    
    def is_failed(self) -> bool:
        """Check if analysis failed"""
        return self.status == AnalysisStatus.FAILED

