"""
FastAPI application entry point.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.database import init_db, close_db
from app.core.exceptions import (
    AppException,
    app_exception_handler,
    validation_exception_handler,
    sqlalchemy_exception_handler,
    general_exception_handler,
)
from app.api.v1.router import api_router
from app.jobs.scheduler import start_scheduler, stop_scheduler

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} in {settings.APP_ENV} environment")
    logger.info(f"Debug mode: {settings.APP_DEBUG}")
    logger.info(f"Mock data enabled: {settings.ENABLE_MOCK_DATA}")
    logger.info(f"Debug API enabled: {settings.ENABLE_DEBUG_API}")
    
    # Initialize database
    await init_db()
    
    # Register data sources
    from app.datasources.registry import DataSourceRegistry
    from app.datasources.harbor.adapter import HarborAdapter
    registry = DataSourceRegistry()
    registry.register(HarborAdapter())
    logger.info(f"Registered {len(registry.list())} data sources")
    
    # Initialize data source records in database
    from app.services.datasource_service import DataSourceService
    from app.core.database import async_session_factory
    async with async_session_factory() as db:
        ds_service = DataSourceService(db)
        await ds_service.initialize_registered_sources()
    
    # Start scheduler
    await start_scheduler()
    logger.info("Scheduler started")
    
    yield
    
    # Shutdown
    await stop_scheduler()
    await close_db()
    logger.info(f"Shutdown {settings.APP_NAME}")


# Create FastAPI application
app = FastAPI(
    title="Overseas Telematics Backend",
    description="海外车联网运维看板后端服务 - Data aggregation and API service for overseas telematics dashboard",
    version="1.0.0",
    docs_url="/docs" if settings.ENABLE_DEBUG_API else None,
    redoc_url="/redoc" if settings.ENABLE_DEBUG_API else None,
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Include API routers
app.include_router(api_router, prefix="/api/v1")

# Health check endpoint (outside v1 for simpler access)
@app.get("/api/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "version": "1.0.0",
    }


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """Root endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs" if settings.ENABLE_DEBUG_API else "disabled",
        "health": "/api/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.APP_PORT,
        reload=settings.APP_DEBUG,
    )
