"""
GraphQL Auth Input Types
"""
import strawberry


@strawberry.input
class RegisterInput:
    """Register input"""

    email: str
    password: str
    confirm_password: str


@strawberry.input
class LoginInput:
    """Login input"""

    email: str
    password: str


@strawberry.input
class RefreshTokenInput:
    """Refresh token input"""

    refresh_token: str
