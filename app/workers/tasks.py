"""
ARQ background tasks.
"""
from typing import Any
import structlog
from sqlalchemy import text
from sqlmodel import select

from app.core.database import get_session_factory
from app.core.redis import get_redis

logger = structlog.get_logger(__name__)

async def flush_difficulty_updates(ctx: dict[str, Any]) -> None:
    """
    Flushes buffered difficulty updates from Redis to the database.
    """
    logger.info("task.flush_difficulty_updates.start")
    redis = get_redis()
    
    # Find all difficulty buffer keys
    cursor = 0
    keys_to_flush = []
    while True:
        cursor, keys = await redis.scan(cursor, match="diff_buf:*", count=100)
        keys_to_flush.extend(keys)
        if cursor == 0:
            break
            
    if not keys_to_flush:
        logger.info("task.flush_difficulty_updates.skip", reason="no_keys")
        return
        
    session_factory = get_session_factory()
    
    async with session_factory() as session:
        for key in keys_to_flush:
            try:
                question_id = int(key.split(":")[1])
                
                # Fetch current buffer values
                raw_data = await redis.hgetall(key)
                if not raw_data:
                    continue
                    
                total_inc = int(raw_data.get("total", 0))
                correct_inc = int(raw_data.get("correct", 0))
                
                if total_inc == 0:
                    continue
                    
                # Atomic update using SQL text
                # difficulty = 100 - (correct/total * 100)
                stmt = text("""
                    UPDATE questions 
                    SET 
                        total_attempts = total_attempts + :total_inc,
                        correct_attempts = correct_attempts + :correct_inc,
                        difficulty_rate = 100.0 - (
                            CAST((correct_attempts + :correct_inc) AS FLOAT) / 
                            NULLIF((total_attempts + :total_inc), 0) * 100.0
                        )
                    WHERE id = :q_id
                """)
                
                await session.execute(stmt, {
                    "total_inc": total_inc,
                    "correct_inc": correct_inc,
                    "q_id": question_id
                })
                
                # Delete the key after successful update
                await redis.delete(key)
                
            except Exception as e:
                logger.error("task.flush_difficulty_updates.error", key=key, error=str(e))
                
        await session.commit()
        
    logger.info("task.flush_difficulty_updates.complete", keys_processed=len(keys_to_flush))
