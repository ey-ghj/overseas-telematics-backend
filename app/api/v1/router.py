"""
API v1 router aggregation.
"""
from fastapi import APIRouter

from app.api.v1 import dashboard, collector, health, datasource

api_router = APIRouter()

# Include all v1 API routers
api_router.include_router(
    health.router,
    prefix="/health",
    tags=["health"],
)

api_router.include_router(
    dashboard.router,
    prefix="/dashboard",
    tags=["dashboard"],
)

api_router.include_router(
    collector.router,
    prefix="/collector",
    tags=["collector"],
)

api_router.include_router(
    datasource.router,
    prefix="/datasources",
    tags=["datasources"],
)

# Debug API (only available when ENABLE_DEBUG_API=true)
from app.core.config import settings
if settings.ENABLE_DEBUG_API:
    from app.api import debug
    api_router.include_router(
        debug.router,
        prefix="/debug",
        tags=["debug"],
    )
