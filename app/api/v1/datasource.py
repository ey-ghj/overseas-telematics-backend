"""
Data source status API endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime, timedelta
import logging

from app.core.database import get_async_session
from app.core.response import success_response, no_data_response
from app.models import DataSource, RawPayload
from app.datasources.registry import registry

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("")
async def list_datasources(db: AsyncSession = Depends(get_async_session)):
    """
    Get list of all registered data sources with their status.
    
    Returns:
        List of data sources with status information
    """
    # Get data sources from database
    result = await db.execute(select(DataSource))
    db_sources = {s.code: s for s in result.scalars().all()}
    
    # Get registered adapters
    registered = registry.list()
    
    sources = []
    for adapter in registered:
        code = adapter.source_code
        
        # Get database status
        db_source = db_sources.get(code)
        
        source_data = {
            "code": code,
            "name": adapter.source_name,
            "type": adapter.source_type,
            "description": adapter.description,
            "status": "unknown",
            "is_enabled": True,
            "is_real_data": True,
            "last_success_at": None,
            "last_failed_at": None,
            "last_error_message": None,
            "is_stale": False,
        }
        
        if db_source:
            source_data["status"] = db_source.status
            source_data["is_enabled"] = db_source.is_enabled
            source_data["is_real_data"] = db_source.is_real_data
            source_data["last_success_at"] = db_source.last_success_at.strftime("%Y-%m-%d %H:%M:%S") if db_source.last_success_at else None
            source_data["last_failed_at"] = db_source.last_failed_at.strftime("%Y-%m-%d %H:%M:%S") if db_source.last_failed_at else None
            source_data["last_error_message"] = db_source.last_error_message
            
            # Calculate stale status
            if db_source.last_success_at:
                minutes_since = (datetime.utcnow() - db_source.last_success_at).total_seconds() / 60
                source_data["is_stale"] = minutes_since > 30
            else:
                source_data["is_stale"] = True
        
        sources.append(source_data)
    
    return success_response(
        data=sources,
        source="registry",
    )


@router.get("/{source_code}")
async def get_datasource_status(
    source_code: str,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get detailed status for a specific data source.
    
    Args:
        source_code: Data source code
        
    Returns:
        Detailed status information
    """
    # Check if registered
    adapter = registry.get(source_code)
    if not adapter:
        return no_data_response(
            reason="not_found",
            source=source_code,
        )
    
    # Get database record
    result = await db.execute(
        select(DataSource).where(DataSource.code == source_code)
    )
    db_source = result.scalar_one_or_none()
    
    # Get latest payloads
    payload_result = await db.execute(
        select(RawPayload)
        .where(RawPayload.source_code == source_code)
        .order_by(desc(RawPayload.received_at))
        .limit(5)
    )
    recent_payloads = payload_result.scalars().all()
    
    # Health check from adapter
    health = await adapter.health_check()
    
    source_data = {
        "code": source_code,
        "name": adapter.source_name,
        "type": adapter.source_type,
        "description": adapter.description,
        "status": "unknown",
        "is_enabled": True,
        "is_real_data": True,
        "is_stale": health.get("status") != "healthy",
        "last_success_at": None,
        "last_failed_at": None,
        "last_error_message": None,
        "health_check": health,
        "recent_payloads": [
            {
                "id": p.id,
                "received_at": p.received_at.strftime("%Y-%m-%d %H:%M:%S"),
                "is_valid": p.is_valid,
                "validation_error": p.validation_error,
            }
            for p in recent_payloads
        ],
    }
    
    if db_source:
        source_data["status"] = db_source.status
        source_data["is_enabled"] = db_source.is_enabled
        source_data["is_real_data"] = db_source.is_real_data
        source_data["last_success_at"] = db_source.last_success_at.strftime("%Y-%m-%d %H:%M:%S") if db_source.last_success_at else None
        source_data["last_failed_at"] = db_source.last_failed_at.strftime("%Y-%m-%d %H:%M:%S") if db_source.last_failed_at else None
        source_data["last_error_message"] = db_source.last_error_message
        
        if db_source.last_success_at:
            minutes_since = (datetime.utcnow() - db_source.last_success_at).total_seconds() / 60
            source_data["is_stale"] = minutes_since > 30
    
    return success_response(
        data=source_data,
        source=source_code,
    )


@router.get("/{source_code}/payloads")
async def get_datasource_payloads(
    source_code: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get recent payloads for a data source.
    
    Args:
        source_code: Data source code
        limit: Number of payloads to return
        
    Returns:
        List of recent payloads
    """
    result = await db.execute(
        select(RawPayload)
        .where(RawPayload.source_code == source_code)
        .order_by(desc(RawPayload.received_at))
        .limit(limit)
    )
    payloads = result.scalars().all()
    
    if not payloads:
        return no_data_response(
            reason="no_data",
            source=source_code,
        )
    
    return success_response(
        data=[
            {
                "id": p.id,
                "source_code": p.source_code,
                "source_type": p.source_type,
                "received_at": p.received_at.strftime("%Y-%m-%d %H:%M:%S"),
                "is_valid": p.is_valid,
                "validation_error": p.validation_error,
                "trace_id": p.trace_id,
            }
            for p in payloads
        ],
        source=source_code,
    )
