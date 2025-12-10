"""Redis client wrapper for caching and rate limiting."""

import json
from typing import Any

import redis.asyncio as redis

from config import get_settings


class RedisService:
    """Service for interacting with Redis."""

    def __init__(self):
        """Initialize Redis client."""
        settings = get_settings()
        self.redis = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )

    async def get(self, key: str) -> str | None:
        """Get a value from Redis."""
        return await self.redis.get(key)

    async def set(
        self,
        key: str,
        value: str,
        expire: int | None = None,
    ) -> None:
        """
        Set a value in Redis.

        Args:
            key: Key to set
            value: Value to store
            expire: Optional expiration in seconds
        """
        if expire:
            await self.redis.setex(key, expire, value)
        else:
            await self.redis.set(key, value)

    async def delete(self, key: str) -> None:
        """Delete a key from Redis."""
        await self.redis.delete(key)

    async def get_json(self, key: str) -> Any | None:
        """Get and parse JSON value."""
        value = await self.get(key)
        if value:
            return json.loads(value)
        return None

    async def set_json(
        self,
        key: str,
        value: Any,
        expire: int | None = None,
    ) -> None:
        """Set a JSON value."""
        await self.set(key, json.dumps(value), expire)

    async def incr(self, key: str) -> int:
        """Increment a counter."""
        return await self.redis.incr(key)

    async def expire(self, key: str, seconds: int) -> None:
        """Set expiration on a key."""
        await self.redis.expire(key, seconds)

    async def ttl(self, key: str) -> int:
        """Get remaining TTL for a key."""
        return await self.redis.ttl(key)

    # Rate limiting methods
    async def check_rate_limit(
        self,
        identifier: str,
        limit: int,
        window: int,
    ) -> tuple[bool, int]:
        """
        Check and update rate limit for an identifier.

        Args:
            identifier: Unique identifier (e.g., IP address)
            limit: Maximum requests allowed
            window: Time window in seconds

        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        key = f"rate_limit:{identifier}"

        current = await self.redis.get(key)
        if current is None:
            await self.redis.setex(key, window, 1)
            return True, limit - 1

        current_count = int(current)
        if current_count >= limit:
            return False, 0

        await self.redis.incr(key)
        return True, limit - current_count - 1

    # Embedding cache methods
    async def get_cached_embedding(self, text_hash: str) -> list[float] | None:
        """Get cached embedding by text hash."""
        key = f"embedding:{text_hash}"
        value = await self.get(key)
        if value:
            return json.loads(value)
        return None

    async def cache_embedding(
        self,
        text_hash: str,
        embedding: list[float],
        expire: int = 3600,  # 1 hour default
    ) -> None:
        """Cache an embedding."""
        key = f"embedding:{text_hash}"
        await self.set(key, json.dumps(embedding), expire)

    async def close(self) -> None:
        """Close the Redis connection."""
        await self.redis.close()

    # Document progress tracking methods
    async def set_document_progress(
        self,
        document_id: str,
        progress: int,
        stage: str,
        message: str = "",
    ) -> None:
        """
        Set document processing progress.

        Args:
            document_id: Document UUID
            progress: Progress percentage (0-100)
            stage: Current processing stage
            message: Optional progress message
        """
        key = f"doc_progress:{document_id}"
        data = {
            "progress": progress,
            "stage": stage,
            "message": message,
        }
        await self.set_json(key, data, expire=3600)  # Expire in 1 hour

    async def get_document_progress(self, document_id: str) -> dict | None:
        """Get document processing progress."""
        key = f"doc_progress:{document_id}"
        return await self.get_json(key)

    async def delete_document_progress(self, document_id: str) -> None:
        """Delete document progress tracking."""
        key = f"doc_progress:{document_id}"
        await self.delete(key)


class SyncRedisService:
    """Synchronous Redis service for Celery tasks."""

    def __init__(self):
        """Initialize sync Redis client."""
        import redis as sync_redis
        settings = get_settings()
        self.redis = sync_redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )

    def set_document_progress(
        self,
        document_id: str,
        progress: int,
        stage: str,
        message: str = "",
    ) -> None:
        """Set document processing progress (sync version)."""
        key = f"doc_progress:{document_id}"
        data = json.dumps({
            "progress": progress,
            "stage": stage,
            "message": message,
        })
        self.redis.setex(key, 3600, data)

    def get_document_progress(self, document_id: str) -> dict | None:
        """Get document processing progress (sync version)."""
        key = f"doc_progress:{document_id}"
        value = self.redis.get(key)
        if value:
            return json.loads(value)
        return None


# Singleton instances
_redis_service: RedisService | None = None
_sync_redis_service: SyncRedisService | None = None


async def get_redis_service() -> RedisService:
    """Get or create the Redis service singleton."""
    global _redis_service
    if _redis_service is None:
        _redis_service = RedisService()
    return _redis_service


def get_sync_redis_service() -> SyncRedisService:
    """Get or create the sync Redis service singleton."""
    global _sync_redis_service
    if _sync_redis_service is None:
        _sync_redis_service = SyncRedisService()
    return _sync_redis_service
