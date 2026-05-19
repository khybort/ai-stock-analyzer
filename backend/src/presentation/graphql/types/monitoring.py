"""
GraphQL Monitoring Types
"""
from typing import List, Optional, Any
import strawberry
from strawberry.scalars import JSON


@strawberry.type
class LogEntryType:
    """Log entry GraphQL type"""

    timestamp: str
    labels: JSON
    message: JSON


@strawberry.type
class LogStatsType:
    """Log statistics GraphQL type"""

    total: int
    info: int
    warning: int
    error: int
    debug: int
    alerts: int
