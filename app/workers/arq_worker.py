"""
ARQ Worker configuration.
"""
from typing import Any
import structlog
from arq.connections import RedisSettings

from app.core.config import settings
from app.workers.tasks import flush_difficulty_updates

logger = structlog.get_logger(__name__)

async def startup(ctx: dict[str, Any]) -> None:
    logger.info("arq.startup")

async def shutdown(ctx: dict[str, Any]) -> None:
    logger.info("arq.shutdown")

class WorkerSettings:
    """
    Settings for the ARQ worker.
    """
    functions = [flush_difficulty_updates]
    redis_settings = RedisSettings.from_dsn(str(settings.REDIS_URL))
    on_startup = startup
    on_shutdown = shutdown
    
    # Run the flush task periodically
    cron_jobs = [
        # In a real app this would use cron_jobs for periodic tasks
        # But ARQ also supports scheduling from the app
    ]
