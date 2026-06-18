"""
Service to handle difficulty updates and test submissions.
Uses Redis HINCRBY to atomically buffer total/correct attempts.
"""
import structlog
from app.core.redis import get_redis

logger = structlog.get_logger(__name__)

async def buffer_difficulty_update(question_id: int, is_correct: bool) -> None:
    """
    Atomically increments the total and correct attempt counters for a question in Redis.
    The ARQ worker will flush these to the DB periodically.
    """
    redis = get_redis()
    key = f"diff_buf:{question_id}"
    
    pipe = redis.pipeline()
    pipe.hincrby(key, "total", 1)
    if is_correct:
        pipe.hincrby(key, "correct", 1)
    
    # We don't set an expiration here because the worker needs to flush it.
    # The worker will delete the key after flushing.
    
    await pipe.execute()
