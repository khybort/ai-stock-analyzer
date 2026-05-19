"""
GraphQL Input Types
"""
from .admin import UpdateUserRoleInput
from .analysis import CreateAnalysisInput, CreateAnalysisWithProviderInput
from .api_key import CreateAPIKeyInput, UpdateAPIKeyInput
from .auth import LoginInput, RefreshTokenInput, RegisterInput
from .schedule import CreateScheduleInput, UpdateScheduleInput
from .widget import CreateWidgetInput, UpdateWidgetInput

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
