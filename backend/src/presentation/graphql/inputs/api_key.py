"""
GraphQL API Key Input Types
"""
from typing import Optional

import strawberry


@strawberry.input
class CreateAPIKeyInput:
    """Create API key input"""

    provider: str
    api_key: str
    model_name: Optional[str] = None


@strawberry.input
class UpdateAPIKeyInput:
    """Update API key input"""

    api_key: Optional[str] = None
    model_name: Optional[str] = None
    is_active: Optional[bool] = None
