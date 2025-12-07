"""
GraphQL Admin Resolvers
"""
from typing import List, Optional
from strawberry.types import Info
import strawberry

from src.infrastructure.database.repositories.user_repository import UserRepository
from src.domain.entities.user import UserRole
from src.presentation.graphql.types.user import UserType, UserRoleEnum
from src.presentation.graphql.inputs.admin import UpdateUserRoleInput
from src.presentation.graphql.middleware.auth import authenticate_graphql_request


@strawberry.type
class AdminResolver:
    """Admin GraphQL resolver"""
    
    @strawberry.field
    async def list_users(
        self,
        limit: Optional[int] = 50,
        offset: Optional[int] = 0,
        info: Info = None,
    ) -> List[UserType]:
        """List all users (admin only)"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        # Check admin role
        if current_user.get("role") != "admin":
            raise ValueError("Admin access required")
        
        db = info.context["db"]
        user_repo = UserRepository(db)
        users = await user_repo.get_all(limit=limit or 50, offset=offset or 0)
        
        return [
            UserType(
                id=user.id,
                email=user.email,
                role=UserRoleEnum(user.role.value),
                created_at=user.created_at,
                updated_at=getattr(user, 'updated_at', None),
            )
            for user in users
        ]
    
    @strawberry.mutation
    async def update_user_role(
        self,
        user_id: int,
        input: UpdateUserRoleInput,
        info: Info = None,
    ) -> UserType:
        """Update user role (admin only)"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        # Check admin role
        if current_user.get("role") != "admin":
            raise ValueError("Admin access required")
        
        db = info.context["db"]
        user_repo = UserRepository(db)
        user = await user_repo.get_by_id(user_id)
        
        if not user:
            raise ValueError("User not found")
        
        new_role = UserRole(input.new_role.value)
        user.update_role(new_role)
        updated_user = await user_repo.update(user)
        
        return UserType(
            id=updated_user.id,
            email=updated_user.email,
            role=UserRoleEnum(updated_user.role.value),
            created_at=updated_user.created_at,
            updated_at=getattr(updated_user, 'updated_at', None),
        )

