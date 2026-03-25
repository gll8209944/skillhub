"""Redis cache adapter with graceful degradation."""

from __future__ import annotations

import hashlib
import json

import structlog

logger = structlog.get_logger()


class CacheAdapter:
    """Thin async wrapper around redis.asyncio with silent fallback on errors."""

    def __init__(self, redis_url: str) -> None:
        self._redis_url = redis_url
        self._redis = None

    async def _get_client(self):
        if self._redis is None:
            try:
                from redis.asyncio import from_url

                self._redis = from_url(self._redis_url, decode_responses=True)
            except Exception:
                logger.warning("cache_connect_failed", url=self._redis_url)
        return self._redis

    async def get(self, key: str) -> str | None:
        try:
            client = await self._get_client()
            if client is None:
                return None
            return await client.get(key)
        except Exception:
            logger.warning("cache_get_failed", key=key)
            return None

    async def set(self, key: str, value: str, ttl: int = 300) -> None:
        try:
            client = await self._get_client()
            if client is None:
                return
            await client.set(key, value, ex=ttl)
        except Exception:
            logger.warning("cache_set_failed", key=key)

    async def delete_pattern(self, pattern: str) -> None:
        try:
            client = await self._get_client()
            if client is None:
                return
            keys = []
            async for key in client.scan_iter(match=pattern):
                keys.append(key)
            if keys:
                await client.delete(*keys)
        except Exception:
            logger.warning("cache_delete_failed", pattern=pattern)

    @staticmethod
    def make_key(prefix: str, **kwargs) -> str:
        raw = json.dumps(kwargs, sort_keys=True, default=str)
        digest = hashlib.sha256(raw.encode()).hexdigest()[:16]
        return f"{prefix}:{digest}"
