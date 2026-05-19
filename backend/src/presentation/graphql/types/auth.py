"""
GraphQL Auth Types
"""
import strawberry


@strawberry.type
class TokenResponse:
    """Token response GraphQL type"""

    access_token: str
    refresh_token: str
    expires_in: int
