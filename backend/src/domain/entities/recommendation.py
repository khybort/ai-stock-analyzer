"""Recommendation entity"""
from datetime import datetime
from typing import Optional
from decimal import Decimal
from enum import Enum


class RecommendationType(str, Enum):
    """Recommendation types"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    STRONG_BUY = "strong_buy"
    STRONG_SELL = "strong_sell"


class Recommendation:
    """Recommendation domain entity"""
    
    def __init__(
        self,
        id: Optional[int],
        stock_id: int,
        user_id: int,
        recommendation_type: RecommendationType,
        score: Decimal,
        reasoning: str,
        confidence: Decimal,
        created_at: Optional[datetime] = None,
    ):
        self.id = id
        self.stock_id = stock_id
        self.user_id = user_id
        self.recommendation_type = recommendation_type
        self.score = score  # 0-100 score
        self.reasoning = reasoning
        self.confidence = confidence  # 0-1 confidence
        self.created_at = created_at or datetime.utcnow()
    
    def is_buy_recommendation(self) -> bool:
        """Check if recommendation is buy"""
        return self.recommendation_type in [
            RecommendationType.BUY,
            RecommendationType.STRONG_BUY,
        ]
    
    def is_sell_recommendation(self) -> bool:
        """Check if recommendation is sell"""
        return self.recommendation_type in [
            RecommendationType.SELL,
            RecommendationType.STRONG_SELL,
        ]
    
    def get_priority(self) -> int:
        """Get recommendation priority (higher is better)"""
        priority_map = {
            RecommendationType.STRONG_BUY: 5,
            RecommendationType.BUY: 4,
            RecommendationType.HOLD: 3,
            RecommendationType.SELL: 2,
            RecommendationType.STRONG_SELL: 1,
        }
        return priority_map.get(self.recommendation_type, 0)

