"""
GraphQL Context
"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from strawberry.types import Info


class GraphQLContext:
    """GraphQL context"""
    
    def __init__(
        self,
        db: AsyncSession,
        current_user: Optional[dict] = None,
    ):
        self.db = db
        self.current_user = current_user


def get_context(info: Info) -> GraphQLContext:
    """Get GraphQL context"""
    return info.context

