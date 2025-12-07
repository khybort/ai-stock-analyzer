"""Rate limiting middleware"""
from typing import Dict
from datetime import datetime, timedelta
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from src.infrastructure.cache.redis_cache import cache


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware"""
    
    def __init__(self, app, requests_per_minute: int = 60, requests_per_hour: int = 1000):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
    
    async def dispatch(self, request: Request, call_next):
        """Check rate limit before processing request"""
        client_ip = request.client.host
        user_id = request.state.get("user_id")
        
        # Use user_id if available, otherwise use IP
        identifier = f"user:{user_id}" if user_id else f"ip:{client_ip}"
        
        # Check minute limit
        minute_key = f"rate_limit:minute:{identifier}:{datetime.utcnow().minute}"
        minute_count = await cache.get(minute_key) or 0
        
        if int(minute_count) >= self.requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
                headers={"Retry-After": "60"},
            )
        
        # Check hour limit
        hour_key = f"rate_limit:hour:{identifier}:{datetime.utcnow().hour}"
        hour_count = await cache.get(hour_key) or 0
        
        if int(hour_count) >= self.requests_per_hour:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Hourly rate limit exceeded. Please try again later.",
                headers={"Retry-After": "3600"},
            )
        
        # Increment counters
        await cache.increment(minute_key)
        await cache.expire(minute_key, 60)
        await cache.increment(hour_key)
        await cache.expire(hour_key, 3600)
        
        response = await call_next(request)
        return response

