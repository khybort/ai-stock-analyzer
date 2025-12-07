"""Stock analysis domain service"""
from typing import Dict, Any
from decimal import Decimal
from src.domain.entities.stock import Stock
from src.domain.entities.analysis import Analysis, AnalysisType
from src.domain.repositories.analysis_repository import IAnalysisRepository


class StockAnalysisService:
    """Domain service for stock analysis logic"""
    
    def __init__(self, analysis_repository: IAnalysisRepository):
        self._analysis_repository = analysis_repository
    
    def calculate_confidence(
        self,
        analysis_result: Dict[str, Any],
        analysis_type: AnalysisType,
    ) -> Decimal:
        """Calculate confidence score for analysis"""
        # Base confidence based on analysis type
        base_confidence = {
            AnalysisType.TECHNICAL: Decimal("0.75"),
            AnalysisType.FUNDAMENTAL: Decimal("0.80"),
            AnalysisType.SENTIMENT: Decimal("0.70"),
            AnalysisType.COMPREHENSIVE: Decimal("0.85"),
        }.get(analysis_type, Decimal("0.70"))
        
        # Adjust based on result quality indicators
        # This is a simplified version - can be enhanced with ML
        if "data_quality" in analysis_result:
            quality_score = Decimal(str(analysis_result["data_quality"]))
            base_confidence = (base_confidence + quality_score) / 2
        
        # Ensure confidence is between 0 and 1
        confidence = max(Decimal("0.0"), min(Decimal("1.0"), base_confidence))
        
        return confidence.quantize(Decimal("0.01"))
    
    def extract_key_metrics(
        self,
        analysis_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Extract key metrics from analysis result"""
        metrics = {}
        
        # Extract common metrics
        if "sentiment" in analysis_result:
            metrics["sentiment"] = analysis_result["sentiment"]
        
        if "price_target" in analysis_result:
            metrics["price_target"] = analysis_result["price_target"]
        
        if "risk_level" in analysis_result:
            metrics["risk_level"] = analysis_result["risk_level"]
        
        if "recommendation" in analysis_result:
            metrics["recommendation"] = analysis_result["recommendation"]
        
        return metrics
    
    def validate_analysis_result(
        self,
        analysis_result: Dict[str, Any],
        analysis_type: AnalysisType,
    ) -> bool:
        """Validate analysis result structure"""
        if not isinstance(analysis_result, dict):
            return False
        
        # Type-specific validations
        if analysis_type == AnalysisType.TECHNICAL:
            return "indicators" in analysis_result or "trend" in analysis_result
        
        if analysis_type == AnalysisType.FUNDAMENTAL:
            return "financial_metrics" in analysis_result or "valuation" in analysis_result
        
        if analysis_type == AnalysisType.SENTIMENT:
            return "sentiment" in analysis_result or "news_analysis" in analysis_result
        
        if analysis_type == AnalysisType.COMPREHENSIVE:
            return (
                "technical" in analysis_result
                or "fundamental" in analysis_result
                or "sentiment" in analysis_result
            )
        
        return True

