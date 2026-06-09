"""
Job to refresh dashboard cache.
"""
import logging
from datetime import datetime
import traceback

from app.core.database import async_session_factory
from app.services.dashboard_service import DashboardService

logger = logging.getLogger(__name__)


async def refresh_dashboard_cache():
    """
    Refresh dashboard cache.
    
    This job:
    1. Refreshes overview cache
    2. Refreshes map cache
    3. Refreshes trends cache
    4. Clears expired caches
    """
    logger.debug("Starting dashboard cache refresh job")
    
    async with async_session_factory() as db:
        try:
            dashboard_service = DashboardService(db)
            
            # Refresh all caches
            results = await dashboard_service.refresh_all_caches()
            
            # Clear expired caches
            from app.services.cache_service import CacheService
            cache_service = CacheService(db)
            cleared = await cache_service.clear_expired()
            
            await db.commit()
            
            logger.debug(f"Cache refresh completed: {results}, cleared {cleared} expired")
            
        except Exception as e:
            logger.error(f"Cache refresh job failed: {e}")
            logger.error(traceback.format_exc())
            await db.rollback()
