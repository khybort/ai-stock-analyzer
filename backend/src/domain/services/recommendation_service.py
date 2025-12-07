"""Recommendation domain service"""
from typing import List
from decimal import Decimal
from src.domain.entities.recommendation import Recommendation, RecommendationType
from src.domain.entities.analysis import Analysis


class RecommendationService:
    """Domain service for recommendation logic"""
    
    def generate_recommendation(
        self,
        analysis: Analysis,
        current_price: Decimal,
        historical_data: List[Decimal],
    ) -> RecommendationType:
        """Generate recommendation type from analysis"""
        if not analysis.is_completed() or not analysis.result:
            return RecommendationType.HOLD
        
        result = analysis.result
        confidence = analysis.confidence or Decimal("0.5")
        
        # Extract signals from analysis
        sentiment = result.get("sentiment", "neutral")
        trend = result.get("trend", "neutral")
        risk_level = result.get("risk_level", "medium")
        
        # Calculate recommendation score
        score = Decimal("50.0")  # Neutral starting point
        
        # Sentiment adjustment
        if sentiment == "very_positive":
            score += Decimal("20.0")
        elif sentiment == "positive":
            score += Decimal("10.0")
        elif sentiment == "negative":
            score -= Decimal("10.0")
        elif sentiment == "very_negative":
            score -= Decimal("20.0")
        
        # Trend adjustment
        if trend == "strong_uptrend":
            score += Decimal("15.0")
        elif trend == "uptrend":
            score += Decimal("7.5")
        elif trend == "downtrend":
            score -= Decimal("7.5")
        elif trend == "strong_downtrend":
            score -= Decimal("15.0")
        
        # Risk adjustment
        if risk_level == "low":
            score += Decimal("5.0")
        elif risk_level == "high":
            score -= Decimal("5.0")
        
        # Apply confidence multiplier
        score = score * confidence
        
        # Clamp score to 0-100
        score = max(Decimal("0.0"), min(Decimal("100.0"), score))
        
        # Determine recommendation type
        if score >= Decimal("80.0"):
            return RecommendationType.STRONG_BUY
        elif score >= Decimal("60.0"):
            return RecommendationType.BUY
        elif score >= Decimal("40.0"):
            return RecommendationType.HOLD
        elif score >= Decimal("20.0"):
            return RecommendationType.SELL
        else:
            return RecommendationType.STRONG_SELL
    
    def calculate_recommendation_score(
        self,
        recommendation_type: RecommendationType,
        confidence: Decimal,
    ) -> Decimal:
        """Calculate numeric score for recommendation"""
        base_scores = {
            RecommendationType.STRONG_BUY: Decimal("90.0"),
            RecommendationType.BUY: Decimal("70.0"),
            RecommendationType.HOLD: Decimal("50.0"),
            RecommendationType.SELL: Decimal("30.0"),
            RecommendationType.STRONG_SELL: Decimal("10.0"),
        }
        
        base_score = base_scores.get(recommendation_type, Decimal("50.0"))
        
        # Adjust by confidence
        score = base_score + (confidence * Decimal("10.0") - Decimal("5.0"))
        
        return max(Decimal("0.0"), min(Decimal("100.0"), score))
    
    def generate_reasoning(
        self,
        analysis: Analysis,
        recommendation_type: RecommendationType,
    ) -> str:
        """Generate human-readable reasoning for recommendation"""
        if not analysis.result:
            return "Insufficient data for recommendation"
        
        result = analysis.result
        reasoning_parts = []
        
        # Add sentiment reasoning
        if "sentiment" in result:
            sentiment = result["sentiment"]
            reasoning_parts.append(f"Market sentiment: {sentiment}")
        
        # Add trend reasoning
        if "trend" in result:
            trend = result["trend"]
            reasoning_parts.append(f"Price trend: {trend}")
        
        # Add risk reasoning
        if "risk_level" in result:
            risk = result["risk_level"]
            reasoning_parts.append(f"Risk level: {risk}")
        
        # Add confidence
        if analysis.confidence:
            confidence_pct = analysis.confidence * 100
            reasoning_parts.append(f"Analysis confidence: {confidence_pct:.1f}%")
        
        if not reasoning_parts:
            return f"Based on {analysis.analysis_type.value} analysis"
        
        return ". ".join(reasoning_parts) + "."

