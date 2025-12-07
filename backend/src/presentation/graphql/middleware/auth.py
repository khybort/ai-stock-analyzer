"""
GraphQL Authentication Middleware
"""
from typing import Optional, Callable, Any
from strawberry.types import Info
from jose import JWTError, jwt
from src.config import settings
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.user_repository import UserRepository


async def get_current_user_from_token(token: str, db) -> Optional[dict]:
    """Get current user from JWT token"""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id: int = payload.get("sub")
        if user_id is None:
            return None
        
        user_repo = UserRepository(db)
        user = await user_repo.get_by_id(user_id)
        if not user:
            return None
        
        return {
            "user_id": user.id,
            "role": user.role.value,
            "email": user.email,
        }
    except JWTError:
        return None


async def authenticate_graphql_request(info: Info) -> Optional[dict]:
    """Authenticate GraphQL request"""
    request = info.context.get("request")
    if not request:
        return None
    
    # Get token from Authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header.split(" ")[1]
    db = info.context.get("db")
    
    if not db:
        async for session in get_db():
            db = session
            break
    
    return await get_current_user_from_token(token, db)

