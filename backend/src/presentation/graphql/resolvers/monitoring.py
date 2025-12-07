"""
GraphQL Monitoring Resolvers
"""
from typing import List, Optional
from strawberry.types import Info
import strawberry

from src.infrastructure.logging.loki_client import loki_client
from src.presentation.graphql.types.monitoring import LogEntryType, LogStatsType
from src.presentation.graphql.middleware.auth import authenticate_graphql_request
from datetime import timedelta


@strawberry.type
class MonitoringResolver:
    """Monitoring GraphQL resolver"""
    
    @strawberry.field
    async def get_logs(
        self,
        service: Optional[str] = None,
        level: Optional[str] = None,
        limit: Optional[int] = 100,
        hours: Optional[int] = 1,
        info: Info = None,
    ) -> List[LogEntryType]:
        """Get logs (admin only)"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        # Check admin role
        if current_user.get("role") != "admin":
            raise ValueError("Admin access required")
        
        try:
            logs = await loki_client.get_logs(
                service=service,
                level=level,
                limit=limit or 100,
                since=timedelta(hours=hours or 1),
            )
            
            return [
                LogEntryType(
                    timestamp=log["timestamp"],
                    labels=log["labels"],
                    message=log["message"],
                )
                for log in logs
            ]
        except Exception as e:
            raise ValueError(f"Failed to fetch logs: {str(e)}")
    
    @strawberry.field
    async def get_error_logs(
        self,
        service: Optional[str] = None,
        limit: Optional[int] = 100,
        hours: Optional[int] = 24,
        info: Info = None,
    ) -> List[LogEntryType]:
        """Get error logs (admin only)"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        # Check admin role
        if current_user.get("role") != "admin":
            raise ValueError("Admin access required")
        
        try:
            logs = await loki_client.get_error_logs(
                service=service,
                limit=limit or 100,
                since=timedelta(hours=hours or 24),
            )
            
            return [
                LogEntryType(
                    timestamp=log["timestamp"],
                    labels=log["labels"],
                    message=log["message"],
                )
                for log in logs
            ]
        except Exception as e:
            raise ValueError(f"Failed to fetch error logs: {str(e)}")
    
    @strawberry.field
    async def get_alert_logs(
        self,
        alert_name: Optional[str] = None,
        service: Optional[str] = None,
        limit: Optional[int] = 100,
        hours: Optional[int] = 24,
        info: Info = None,
    ) -> List[LogEntryType]:
        """Get alert logs (admin only)"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        # Check admin role
        if current_user.get("role") != "admin":
            raise ValueError("Admin access required")
        
        try:
            logs = await loki_client.get_alert_logs(
                alert_name=alert_name,
                service=service,
                limit=limit or 100,
                since=timedelta(hours=hours or 24),
            )
            
            return [
                LogEntryType(
                    timestamp=log["timestamp"],
                    labels=log["labels"],
                    message=log["message"],
                )
                for log in logs
            ]
        except Exception as e:
            raise ValueError(f"Failed to fetch alert logs: {str(e)}")
    
    @strawberry.field
    async def get_log_stats(
        self,
        service: Optional[str] = None,
        hours: Optional[int] = 1,
        info: Info = None,
    ) -> LogStatsType:
        """Get log statistics (admin only)"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        # Check admin role
        if current_user.get("role") != "admin":
            raise ValueError("Admin access required")
        
        try:
            stats = await loki_client.get_log_statistics(
                service=service,
                since=timedelta(hours=hours or 1),
            )
            
            return LogStatsType(
                total=stats.get("total", 0),
                info=stats.get("info", 0),
                warning=stats.get("warning", 0),
                error=stats.get("error", 0),
                debug=stats.get("debug", 0),
                alerts=stats.get("alerts", 0),
            )
        except Exception as e:
            raise ValueError(f"Failed to fetch log statistics: {str(e)}")
    
    @strawberry.field
    async def get_services(
        self,
        info: Info = None,
    ) -> List[str]:
        """Get available services (admin only)"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        # Check admin role
        if current_user.get("role") != "admin":
            raise ValueError("Admin access required")
        
        try:
            services = await loki_client.get_services()
            return services
        except Exception as e:
            raise ValueError(f"Failed to fetch services: {str(e)}")

