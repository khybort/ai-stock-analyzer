"""
GraphQL Admin Input Types
"""
import strawberry

from ..types.user import UserRoleEnum


@strawberry.input
class UpdateUserRoleInput:
    """Update user role input"""

    new_role: UserRoleEnum
