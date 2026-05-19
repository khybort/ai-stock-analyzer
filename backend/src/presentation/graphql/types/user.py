"""
GraphQL User Types
"""
from datetime import datetime
from typing import Optional
from enum import Enum
import strawberry


class UserRoleEnum(str, Enum):
    """User role enum"""

    ADMIN = "admin"
    PREMIUM = "premium"
    FREE = "free"


# Convert to Strawberry enum
UserRoleEnum = strawberry.enum(UserRoleEnum)


@strawberry.type
class UserType:
    """User GraphQL type"""

    id: int
    email: str
    role: UserRoleEnum
    created_at: datetime
    updated_at: Optional[datetime] = None
