"""Redis cache implementation"""
import json
from typing import Optional, Any
import redis.asyncio as redis
from src.config import settings


class RedisCache:
    """Redis cache service"""
    
    def __init__(self):
        self._client: Optional[redis.Redis] = None
    
    async def connect(self):
        """Connect to Redis"""
        if not self._client:
            self._client = await redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self._client:
            await self._client.close()
            self._client = None
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self._client:
            await self.connect()
        
        value = await self._client.get(key)
        if value is None:
            return None
        
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set value in cache"""
        if not self._client:
            await self.connect()
        
        if ttl is None:
            ttl = settings.REDIS_CACHE_TTL
        
        serialized = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
        return await self._client.setex(key, ttl, serialized)
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self._client:
            await self.connect()
        
        return await self._client.delete(key) > 0
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        if not self._client:
            await self.connect()
        
        return await self._client.exists(key) > 0
    
    async def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching pattern"""
        if not self._client:
            await self.connect()
        
        keys = []
        async for key in self._client.scan_iter(match=pattern):
            keys.append(key)
        
        if keys:
            return await self._client.delete(*keys)
        return 0
    
    async def increment(self, key: str, amount: int = 1) -> int:
        """Increment value"""
        if not self._client:
            await self.connect()
        
        return await self._client.incrby(key, amount)
    
    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration on key"""
        if not self._client:
            await self.connect()
        
        return await self._client.expire(key, ttl)


# Global cache instance
cache = RedisCache()

