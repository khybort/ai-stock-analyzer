"""
GraphQL User Types
"""
from datetime import datetime
from enum import Enum
from typing import Optional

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
