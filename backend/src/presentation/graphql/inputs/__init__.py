"""
GraphQL Input Types
"""
from .auth import RegisterInput, LoginInput, RefreshTokenInput
from .analysis import CreateAnalysisInput, CreateAnalysisWithProviderInput
from .schedule import CreateScheduleInput, UpdateScheduleInput
from .widget import CreateWidgetInput, UpdateWidgetInput
from .api_key import CreateAPIKeyInput, UpdateAPIKeyInput
from .admin import UpdateUserRoleInput

__all__ = [
    "RegisterInput",
    "LoginInput",
    "RefreshTokenInput",
    "CreateAnalysisInput",
    "CreateAnalysisWithProviderInput",
    "CreateScheduleInput",
    "UpdateScheduleInput",
    "CreateWidgetInput",
    "UpdateWidgetInput",
    "CreateAPIKeyInput",
    "UpdateAPIKeyInput",
    "UpdateUserRoleInput",
]

