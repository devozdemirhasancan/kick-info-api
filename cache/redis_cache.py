"""
Redis cache implementation for the Kick API
"""
import json
import time
from typing import Optional, Dict, Any
import redis.asyncio as redis

from config.settings import settings
from core.models import ChannelData, CacheData


class RedisCache:
    """Redis-based cache for API responses"""

    def __init__(self):
        self.client: Optional[redis.Redis] = None

    async def initialize(self):
        """Initialize Redis connection"""
        try:
            self.client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD,
                decode_responses=True
            )
            # Test connection
            await self.client.ping()
            print("✅ Redis cache initialized successfully")
        except Exception as e:
            print(f"⚠️  Redis cache unavailable: {e}")
            print("💡 Cache will be disabled, but API will still work")
            self.client = None

    async def close(self):
        """Close Redis connection"""
        if self.client:
            await self.client.close()

    def _make_key(self, channel: str, data_type: str) -> str:
        """Generate cache key"""
        return f"kick:{data_type}:{channel}"

    async def get(self, channel: str, data_type: str) -> Optional[ChannelData]:
        """
        Get cached data for a channel

        Args:
            channel: Channel name
            data_type: Type of data (followers/viewers)

        Returns:
            Cached ChannelData or None if not found/expired
        """
        if not self.client:
            return None

        try:
            key = self._make_key(channel, data_type)
            cached_data = await self.client.get(key)

            if cached_data:
                cache_data = CacheData.parse_raw(cached_data)
                # Check if data is still valid
                if time.time() - cache_data.timestamp < cache_data.ttl:
                    return cache_data.data
                else:
                    # Data expired, remove it
                    await self.client.delete(key)

            return None
        except Exception as e:
            print(f"Cache get error: {e}")
            return None

    async def set(self, channel: str, data_type: str, data: ChannelData):
        """
        Cache data for a channel

        Args:
            channel: Channel name
            data_type: Type of data (followers/viewers)
            data: Data to cache
        """
        if not self.client:
            return

        try:
            key = self._make_key(channel, data_type)
            cache_data = CacheData(
                data=data,
                timestamp=time.time(),
                ttl=settings.CACHE_TTL_SECONDS
            )

            await self.client.setex(
                key,
                settings.CACHE_TTL_SECONDS,
                cache_data.json()
            )
        except Exception as e:
            print(f"Cache set error: {e}")

    async def invalidate(self, channel: str):
        """
        Invalidate all cached data for a channel

        Args:
            channel: Channel name
        """
        if not self.client:
            return

        try:
            # Remove both followers and viewers cache
            keys = [
                self._make_key(channel, "followers"),
                self._make_key(channel, "viewers")
            ]
            await self.client.delete(*keys)
        except Exception as e:
            print(f"Cache invalidate error: {e}")

    async def clear_all(self):
        """Clear all cached data"""
        if not self.client:
            return

        try:
            # Delete all keys with kick:* pattern
            keys = await self.client.keys("kick:*")
            if keys:
                await self.client.delete(*keys)
        except Exception as e:
            print(f"Cache clear error: {e}")

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        if not self.client:
            return {"status": "disconnected"}

        try:
            info = await self.client.info()
            keys_count = await self.client.dbsize()

            return {
                "status": "connected",
                "keys_count": keys_count,
                "memory_used": info.get("used_memory_human", "N/A"),
                "uptime_days": info.get("uptime_in_days", 0)
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
