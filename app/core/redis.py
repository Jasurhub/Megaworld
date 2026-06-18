"""
Redis connection pool — shared across HTTP handlers, ARQ workers, and middleware.
"""
from __future__ import annotations

import structlog
from redis.asyncio import Redis, ConnectionPool

from app.core.config import settings

logger = structlog.get_logger(__name__)

_pool: ConnectionPool | None = None


def get_redis_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool.from_url(
            str(settings.REDIS_URL),
            max_connections=50,
            decode_responses=True,
        )
    return _pool


def get_redis() -> Redis:  # type: ignore[type-arg]
    return Redis(connection_pool=get_redis_pool())


async def close_redis() -> None:
    global _pool
    if _pool is not None:
        await _pool.aclose()
        _pool = None
        logger.info("redis.pool_closed")
