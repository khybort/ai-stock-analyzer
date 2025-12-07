"""
Monitoring API Endpoints
Clean Architecture - Presentation Layer
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from src.infrastructure.database.base import get_db
from src.infrastructure.logging.loki_client import loki_client
from src.presentation.middleware.role_based_auth import require_admin
from src.presentation.middleware.auth import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])


@router.get("/logs", response_model=List[Dict[str, Any]])
async def get_logs(
    service: Optional[str] = Query(None, description="Filter by service name"),
    level: Optional[str] = Query(None, description="Filter by log level (INFO, WARNING, ERROR, DEBUG)"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of logs"),
    hours: int = Query(1, ge=1, le=168, description="Hours to look back"),
    current_user: dict = Depends(require_admin),
):
    """
    Get logs from Loki
    
    Admin only endpoint for viewing system logs
    """
    try:
        if service:
            logs = await loki_client.get_service_logs(
                service=service,
                level=level,
                limit=limit,
                hours=hours,
            )
        else:
            query = "{}"
            if level:
                query = f'{{level="{level}"}}'
            start_time = datetime.utcnow() - timedelta(hours=hours)
            logs = await loki_client.query_logs(query, limit=limit, start_time=start_time)

        return logs
    except Exception as e:
        logger.error(f"Error fetching logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch logs: {str(e)}",
        )


@router.get("/logs/errors", response_model=List[Dict[str, Any]])
async def get_error_logs(
    service: Optional[str] = Query(None, description="Filter by service name"),
    limit: int = Query(100, ge=1, le=1000),
    hours: int = Query(24, ge=1, le=168),
    current_user: dict = Depends(require_admin),
):
    """
    Get error logs from Loki
    
    Admin only endpoint for viewing error logs
    """
    try:
        logs = await loki_client.get_error_logs(
            service=service,
            limit=limit,
            hours=hours,
        )
        return logs
    except Exception as e:
        logger.error(f"Error fetching error logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch error logs: {str(e)}",
        )


@router.get("/logs/alerts", response_model=List[Dict[str, Any]])
async def get_alert_logs(
    alert_name: Optional[str] = Query(None, description="Filter by alert name"),
    limit: int = Query(100, ge=1, le=1000),
    hours: int = Query(24, ge=1, le=168),
    current_user: dict = Depends(require_admin),
):
    """
    Get alert logs from Loki
    
    Admin only endpoint for viewing alert logs
    """
    try:
        logs = await loki_client.get_alert_logs(
            alert_name=alert_name,
            limit=limit,
            hours=hours,
        )
        return logs
    except Exception as e:
        logger.error(f"Error fetching alert logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch alert logs: {str(e)}",
        )


@router.get("/logs/query", response_model=List[Dict[str, Any]])
async def query_logs(
    query: str = Query(..., description="LogQL query string"),
    limit: int = Query(100, ge=1, le=1000),
    start_time: Optional[datetime] = Query(None, description="Start time (ISO format)"),
    end_time: Optional[datetime] = Query(None, description="End time (ISO format)"),
    current_user: dict = Depends(require_admin),
):
    """
    Execute custom LogQL query
    
    Admin only endpoint for advanced log querying
    """
    try:
        logs = await loki_client.query_logs(
            query=query,
            limit=limit,
            start_time=start_time,
            end_time=end_time,
        )
        return logs
    except Exception as e:
        logger.error(f"Error executing log query: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid query or error: {str(e)}",
        )


@router.get("/services", response_model=List[str])
async def get_services(
    current_user: dict = Depends(require_admin),
):
    """
    Get list of available services in logs
    
    Admin only endpoint
    """
    try:
        # Query for distinct services
        query = '{service=~".+"}'
        logs = await loki_client.query_logs(query, limit=1000)
        
        services = set()
        for log in logs:
            if "service" in log.get("labels", {}):
                services.add(log["labels"]["service"])
        
        return sorted(list(services))
    except Exception as e:
        logger.error(f"Error fetching services: {e}")
        return []


@router.get("/stats", response_model=Dict[str, Any])
async def get_log_stats(
    hours: int = Query(24, ge=1, le=168),
    current_user: dict = Depends(require_admin),
):
    """
    Get log statistics
    
    Admin only endpoint for log analytics
    """
    try:
        start_time = datetime.utcnow() - timedelta(hours=hours)
        
        # Get counts by level
        error_logs = await loki_client.get_error_logs(limit=1000, hours=hours)
        warning_logs = await loki_client.query_logs(
            '{level="WARNING"}',
            limit=1000,
            start_time=start_time,
        )
        info_logs = await loki_client.query_logs(
            '{level="INFO"}',
            limit=1000,
            start_time=start_time,
        )
        alert_logs = await loki_client.get_alert_logs(limit=1000, hours=hours)
        
        return {
            "total_errors": len(error_logs),
            "total_warnings": len(warning_logs),
            "total_info": len(info_logs),
            "total_alerts": len(alert_logs),
            "time_range_hours": hours,
            "timestamp": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error fetching log stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch stats: {str(e)}",
        )

