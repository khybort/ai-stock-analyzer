"""
Loki Client for Log Aggregation
Clean Architecture - Infrastructure Layer
"""
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx

from src.config import settings

logger = logging.getLogger(__name__)


class LokiClient:
    """Client for interacting with Loki log aggregation system"""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.LOKI_URL or "http://loki:3100"
        self.timeout = 30.0
        # Remove trailing slash if present
        if self.base_url.endswith("/"):
            self.base_url = self.base_url[:-1]

    async def query_logs(
        self,
        query: str,
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Query logs from Loki using LogQL

        Args:
            query: LogQL query string
            limit: Maximum number of log entries to return
            start_time: Start time for query (default: 1 hour ago)
            end_time: End time for query (default: now)

        Returns:
            List of log entries with metadata
        """
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=1)
        if not end_time:
            end_time = datetime.utcnow()

        # Convert to nanoseconds (Loki uses nanoseconds)
        start_ns = int(start_time.timestamp() * 1e9)
        end_ns = int(end_time.timestamp() * 1e9)

        url = f"{self.base_url}/loki/api/v1/query_range"
        params = {
            "query": query,
            "limit": limit,
            "start": start_ns,
            "end": end_ns,
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                logs = []
                if "data" in data and "result" in data["data"]:
                    for stream in data["data"]["result"]:
                        if "values" in stream:
                            for value in stream["values"]:
                                timestamp_ns, log_line = value
                                timestamp = datetime.fromtimestamp(int(timestamp_ns) / 1e9)
                                logs.append(
                                    {
                                        "timestamp": timestamp.isoformat(),
                                        "message": log_line,
                                        "labels": stream.get("stream", {}),
                                    }
                                )

                # Sort by timestamp descending
                logs.sort(key=lambda x: x["timestamp"], reverse=True)
                return logs

        except Exception as e:
            logger.error(f"Error querying Loki: {e}")
            return []

    async def get_error_logs(
        self,
        service: Optional[str] = None,
        limit: int = 100,
        hours: int = 24,
    ) -> List[Dict[str, Any]]:
        """
        Get error logs from Loki

        Args:
            service: Service name filter (e.g., 'backend', 'celery')
            limit: Maximum number of logs
            hours: Number of hours to look back

        Returns:
            List of error log entries
        """
        query = '{level="ERROR"}'
        if service:
            query = f'{{level="ERROR", service="{service}"}}'

        start_time = datetime.utcnow() - timedelta(hours=hours)
        return await self.query_logs(query, limit=limit, start_time=start_time)

    async def get_service_logs(
        self,
        service: str,
        level: Optional[str] = None,
        limit: int = 100,
        hours: int = 1,
    ) -> List[Dict[str, Any]]:
        """
        Get logs for a specific service

        Args:
            service: Service name
            level: Log level filter (INFO, WARNING, ERROR, DEBUG)
            limit: Maximum number of logs
            hours: Number of hours to look back

        Returns:
            List of log entries
        """
        query = f'{{service="{service}"}}'
        if level:
            query = f'{{service="{service}", level="{level}"}}'

        start_time = datetime.utcnow() - timedelta(hours=hours)
        return await self.query_logs(query, limit=limit, start_time=start_time)

    async def get_alert_logs(
        self,
        alert_name: Optional[str] = None,
        limit: int = 100,
        hours: int = 24,
    ) -> List[Dict[str, Any]]:
        """
        Get alert-related logs

        Args:
            alert_name: Specific alert name to filter
            limit: Maximum number of logs
            hours: Number of hours to look back

        Returns:
            List of alert log entries
        """
        query = '{type="alert"}'
        if alert_name:
            query = f'{{type="alert", alert_name="{alert_name}"}}'

        start_time = datetime.utcnow() - timedelta(hours=hours)
        return await self.query_logs(query, limit=limit, start_time=start_time)

    async def get_metrics(
        self,
        query: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Get metrics from Loki (if using Loki for metrics)

        Args:
            query: LogQL metric query
            start_time: Start time
            end_time: End time

        Returns:
            Metrics data
        """
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=1)
        if not end_time:
            end_time = datetime.utcnow()

        start_ns = int(start_time.timestamp() * 1e9)
        end_ns = int(end_time.timestamp() * 1e9)

        url = f"{self.base_url}/loki/api/v1/query_range"
        params = {
            "query": query,
            "start": start_ns,
            "end": end_ns,
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Error querying Loki metrics: {e}")
            return {}


# Singleton instance
loki_client = LokiClient()
