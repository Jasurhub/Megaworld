"""
Cache service — Redis-backed get/set/invalidate for hot data.
Keys are namespaced: cache:{namespace}:{id}
"""
from __future__ import annotations

import json
from typing import Any

import structlog

from app.core.config import settings
from app.core.redis import get_redis

logger = structlog.get_logger(__name__)


async def cache_get(namespace: str, key: str) -> Any | None:
    redis = get_redis()
    raw = await redis.get(f"cache:{namespace}:{key}")
    if raw is None:
        return None
    return json.loads(raw)


async def cache_set(namespace: str, key: str, value: Any, ttl: int | None = None) -> None:
    redis = get_redis()
    await redis.set(
        f"cache:{namespace}:{key}",
        json.dumps(value, default=str),
        ex=ttl or settings.REDIS_CACHE_TTL,
    )


async def cache_delete(namespace: str, key: str) -> None:
    redis = get_redis()
    await redis.delete(f"cache:{namespace}:{key}")


async def cache_delete_pattern(pattern: str) -> None:
    """Delete all keys matching a glob pattern — use sparingly (SCAN-based)."""
    redis = get_redis()
    cursor = 0
    while True:
        cursor, keys = await redis.scan(cursor, match=pattern, count=100)
        if keys:
            await redis.delete(*keys)
        if cursor == 0:
            break
    logger.debug("cache.invalidated", pattern=pattern)
