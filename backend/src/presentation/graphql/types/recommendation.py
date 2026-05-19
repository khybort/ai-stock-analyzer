"""
GraphQL Recommendation Types
"""
from datetime import datetime
from decimal import Decimal
from typing import Optional

import strawberry


@strawberry.type
class RecommendationType:
    """Recommendation GraphQL type"""

    id: int
    stock_id: int
    user_id: int
    recommendation: str  # BUY, SELL, HOLD
    confidence: Decimal
    reasoning: Optional[str] = None
    created_at: datetime
