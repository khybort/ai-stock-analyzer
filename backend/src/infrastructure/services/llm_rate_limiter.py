"""LLM provider-specific rate limiting service"""
from typing import Optional
from datetime import datetime, timedelta
from fastapi import HTTPException, status
from src.infrastructure.cache.redis_cache import cache
from src.domain.entities.user_api_key import LLMProvider
from src.config import settings
import logging

logger = logging.getLogger(__name__)


class LLMRateLimiter:
    """Rate limiter for LLM API calls per provider"""
    
    # Provider-specific rate limits (requests per hour)
    PROVIDER_LIMITS = {
        LLMProvider.OPENAI: 100,  # OpenAI has generous limits
        LLMProvider.ANTHROPIC: 50,  # Claude has stricter limits
        LLMProvider.GEMINI: 60,  # Gemini free tier limits
        LLMProvider.LOCAL: 1000,  # Local has no API limits, but we limit to prevent abuse
    }
    
    # Per-user limits (separate from provider limits)
    USER_LIMITS = {
        LLMProvider.OPENAI: 50,  # Per user per hour
        LLMProvider.ANTHROPIC: 30,
        LLMProvider.GEMINI: 40,
        LLMProvider.LOCAL: 500,
    }
    
    @classmethod
    async def check_rate_limit(
        cls,
        user_id: int,
        provider: LLMProvider,
        increment: bool = True,
    ) -> bool:
        """
        Check if user can make LLM request for given provider
        
        Args:
            user_id: User ID
            provider: LLM provider
            increment: Whether to increment counter if allowed
            
        Returns:
            True if allowed, False otherwise
            
        Raises:
            HTTPException if rate limit exceeded
        """
        # Get limits for provider
        provider_limit = cls.PROVIDER_LIMITS.get(provider, 50)
        user_limit = cls.USER_LIMITS.get(provider, 30)
        
        # Check global provider limit (all users combined)
        provider_key = f"llm_rate_limit:provider:{provider.value}:hour:{datetime.utcnow().hour}"
        provider_count = await cache.get(provider_key) or 0
        
        if int(provider_count) >= provider_limit:
            logger.warning(f"Global rate limit exceeded for provider {provider.value}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {provider.value}. Please try again later or use a different provider.",
                headers={
                    "Retry-After": "3600",
                    "X-RateLimit-Provider": provider.value,
                    "X-RateLimit-Limit": str(provider_limit),
                },
            )
        
        # Check user-specific limit
        user_key = f"llm_rate_limit:user:{user_id}:provider:{provider.value}:hour:{datetime.utcnow().hour}"
        user_count = await cache.get(user_key) or 0
        
        if int(user_count) >= user_limit:
            logger.warning(f"User {user_id} rate limit exceeded for provider {provider.value}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Your rate limit for {provider.value} has been exceeded. Please try again later or use a different provider.",
                headers={
                    "Retry-After": "3600",
                    "X-RateLimit-User": str(user_id),
                    "X-RateLimit-Provider": provider.value,
                    "X-RateLimit-Limit": str(user_limit),
                    "X-RateLimit-Remaining": "0",
                },
            )
        
        # Increment counters if allowed
        if increment:
            await cache.increment(provider_key)
            await cache.expire(provider_key, 3600)  # 1 hour TTL
            
            await cache.increment(user_key)
            await cache.expire(user_key, 3600)  # 1 hour TTL
        
        return True
    
    @classmethod
    async def get_rate_limit_status(
        cls,
        user_id: int,
        provider: LLMProvider,
    ) -> dict:
        """Get current rate limit status for user and provider"""
        provider_limit = cls.PROVIDER_LIMITS.get(provider, 50)
        user_limit = cls.USER_LIMITS.get(provider, 30)
        
        provider_key = f"llm_rate_limit:provider:{provider.value}:hour:{datetime.utcnow().hour}"
        user_key = f"llm_rate_limit:user:{user_id}:provider:{provider.value}:hour:{datetime.utcnow().hour}"
        
        provider_count = int(await cache.get(provider_key) or 0)
        user_count = int(await cache.get(user_key) or 0)
        
        return {
            "provider": provider.value,
            "provider_limit": provider_limit,
            "provider_used": provider_count,
            "provider_remaining": max(0, provider_limit - provider_count),
            "user_limit": user_limit,
            "user_used": user_count,
            "user_remaining": max(0, user_limit - user_count),
            "reset_at": (datetime.utcnow() + timedelta(hours=1)).isoformat(),
        }
    
    @classmethod
    async def reset_rate_limit(
        cls,
        user_id: Optional[int] = None,
        provider: Optional[LLMProvider] = None,
    ):
        """Reset rate limit counters (admin function)"""
        if user_id and provider:
            user_key = f"llm_rate_limit:user:{user_id}:provider:{provider.value}:hour:{datetime.utcnow().hour}"
            await cache.delete(user_key)
            logger.info(f"Reset rate limit for user {user_id} and provider {provider.value}")
        elif provider:
            provider_key = f"llm_rate_limit:provider:{provider.value}:hour:{datetime.utcnow().hour}"
            await cache.delete(provider_key)
            logger.info(f"Reset rate limit for provider {provider.value}")
        else:
            # Reset all (use with caution)
            logger.warning("Resetting all LLM rate limits")
            # This would require pattern matching, which Redis supports with SCAN
            # For now, we'll just log a warning

