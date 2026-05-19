"""
GraphQL Analysis Input Types
"""
from typing import Optional

import strawberry


@strawberry.input
class CreateAnalysisInput:
    """Create analysis input"""

    stock_id: int
    analysis_type: str
    prompt: Optional[str] = None


@strawberry.input
class CreateAnalysisWithProviderInput:
    """Create analysis with provider input"""

    stock_id: int
    analysis_type: str
    provider: str
    model_name: Optional[str] = None
    prompt: Optional[str] = None
