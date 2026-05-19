"""
GraphQL Recommendation Resolvers
"""
from decimal import Decimal
from typing import List, Optional

import strawberry
from strawberry.types import Info

from src.application.use_cases.get_recommendations_use_case import GetRecommendationsUseCase
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.presentation.graphql.middleware.auth import authenticate_graphql_request
from src.presentation.graphql.types.recommendation import RecommendationType


@strawberry.type
class RecommendationResolver:
    """Recommendation GraphQL resolver"""

    @strawberry.field
    async def list_recommendations(
        self,
        stock_id: Optional[int] = None,
        min_score: Optional[float] = None,
        limit: Optional[int] = 10,
        info: Info = None,
    ) -> List[RecommendationType]:
        """List recommendations"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")

        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = RecommendationRepository(db)
        stock_repo = StockRepository(db)

        use_case = GetRecommendationsUseCase(
            recommendation_repository=repo,
            stock_repository=stock_repo,
        )

        if stock_id:
            recommendations = await use_case.get_stock_recommendations(
                stock_id=stock_id,
                user_id=user_id,
                limit=limit or 10,
            )
        else:
            min_score_decimal = Decimal(str(min_score)) if min_score else None
            recommendations = await use_case.get_user_recommendations(
                user_id=user_id,
                limit=limit or 10,
                min_score=min_score_decimal,
            )

        return [
            RecommendationType(
                id=r.id,
                stock_id=r.stock_id,
                user_id=r.user_id,
                recommendation=r.recommendation_type.value
                if hasattr(r, "recommendation_type")
                else str(r.recommendation),
                confidence=r.confidence,
                reasoning=r.reasoning,
                created_at=r.created_at,
            )
            for r in recommendations
        ]
