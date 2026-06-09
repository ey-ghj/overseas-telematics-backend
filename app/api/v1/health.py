"""
Health check API endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging
from datetime import datetime

from app.core.database import get_async_session
from app.core.config import settings
from app.datasources.registry import registry
from app.jobs.scheduler import get_scheduler_status

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("")
async def health_check(db: AsyncSession = Depends(get_async_session)):
    """
    Basic health check endpoint.
    
    Returns:
        Health status of the service
    """
    # Check database connection
    db_status = "healthy"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"
    
    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": settings.APP_ENV,
        "version": "1.0.0",
        "components": {
            "database": db_status,
            "scheduler": "enabled" if settings.SCHEDULER_ENABLED else "disabled",
        }
    }


@router.get("/data-sources")
async def data_sources_health():
    """
    Health check for all registered data sources.
    
    Returns:
        Health status of all data sources
    """
    sources = registry.list()
    results = []
    
    for source in sources:
        try:
            health = await source.health_check()
            results.append(health)
        except Exception as e:
            results.append({
                "source_code": source.source_code,
                "status": "error",
                "last_check": datetime.utcnow(),
                "message": str(e),
            })
    
    return {
        "total_sources": len(sources),
        "sources": results,
    }


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_async_session)):
    """
    Readiness probe for Kubernetes/container orchestration.
    
    Returns:
        200 if service is ready to accept traffic
    """
    try:
        await db.execute(text("SELECT 1"))
        return {"ready": True}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return {"ready": False, "error": str(e)}


@router.get("/live")
async def liveness_check():
    """
    Liveness probe for Kubernetes/container orchestration.
    
    Returns:
        200 if service is alive
    """
    return {"alive": True}


@router.get("/scheduler")
async def scheduler_status():
    """
    Get scheduler status.
    
    Returns:
        Scheduler status and job information
    """
    return get_scheduler_status()
