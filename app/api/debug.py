"""
Debug API endpoints for development and troubleshooting.
Disabled in production by default.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional
import logging

from app.core.database import get_async_session
from app.core.config import settings
from app.core.response import success_response, error_response
from app.models import RawPayload, DashboardCache, MetricSnapshot

router = APIRouter()
logger = logging.getLogger(__name__)


def check_debug_enabled():
    """Check if debug API is enabled."""
    if not settings.ENABLE_DEBUG_API:
        raise HTTPException(
            status_code=403,
            detail="Debug API is disabled in production"
        )
    return True


@router.get("/raw/latest", dependencies=[Depends(check_debug_enabled)])
async def get_latest_raw_payloads(
    source_code: Optional[str] = None,
    limit: int = 10,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get latest raw payloads.
    
    Args:
        source_code: Optional source code filter
        limit: Number of results (max 50)
        
    Returns:
        List of raw payloads
    """
    limit = min(limit, 50)
    
    query = select(RawPayload).order_by(desc(RawPayload.received_at)).limit(limit)
    
    if source_code:
        query = query.where(RawPayload.source_code == source_code)
    
    result = await db.execute(query)
    payloads = result.scalars().all()
    
    return success_response(
        data=[
            {
                "id": p.id,
                "source_code": p.source_code,
                "source_type": p.source_type,
                "payload_json": p.payload_json,
                "source_ip": p.source_ip,
                "received_at": p.received_at.strftime("%Y-%m-%d %H:%M:%S"),
                "is_valid": p.is_valid,
                "validation_error": p.validation_error,
                "trace_id": p.trace_id,
                "processed": p.processed,
            }
            for p in payloads
        ],
        source="debug",
    )


@router.get("/raw/{source_code}", dependencies=[Depends(check_debug_enabled)])
async def get_raw_payloads_by_source(
    source_code: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get raw payloads for a specific source.
    
    Args:
        source_code: Data source code
        limit: Number of results
        
    Returns:
        List of raw payloads
    """
    limit = min(limit, 50)
    
    result = await db.execute(
        select(RawPayload)
        .where(RawPayload.source_code == source_code)
        .order_by(desc(RawPayload.received_at))
        .limit(limit)
    )
    payloads = result.scalars().all()
    
    if not payloads:
        return error_response(
            code=404,
            message=f"No payloads found for source: {source_code}",
        )
    
    return success_response(
        data=[
            {
                "id": p.id,
                "payload_json": p.payload_json,
                "received_at": p.received_at.strftime("%Y-%m-%d %H:%M:%S"),
                "is_valid": p.is_valid,
                "validation_error": p.validation_error,
            }
            for p in payloads
        ],
        source="debug",
    )


@router.get("/cache/{cache_key}", dependencies=[Depends(check_debug_enabled)])
async def get_cache_by_key(
    cache_key: str,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get cache data by key.
    
    Args:
        cache_key: Cache key
        
    Returns:
        Cached data
    """
    result = await db.execute(
        select(DashboardCache).where(DashboardCache.cache_key == cache_key)
    )
    cache = result.scalar_one_or_none()
    
    if not cache:
        return error_response(
            code=404,
            message=f"Cache not found: {cache_key}",
        )
    
    return success_response(
        data={
            "cache_key": cache.cache_key,
            "cache_json": cache.cache_json,
            "updated_at": cache.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
            "expires_at": cache.expires_at.strftime("%Y-%m-%d %H:%M:%S") if cache.expires_at else None,
            "is_stale": cache.is_stale,
            "source_summary": cache.source_summary,
        },
        source="debug",
    )


@router.get("/cache", dependencies=[Depends(check_debug_enabled)])
async def list_all_caches(
    db: AsyncSession = Depends(get_async_session),
):
    """
    List all cache keys and their status.
    
    Returns:
        List of cache status
    """
    result = await db.execute(select(DashboardCache))
    caches = result.scalars().all()
    
    return success_response(
        data=[
            {
                "cache_key": c.cache_key,
                "updated_at": c.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                "expires_at": c.expires_at.strftime("%Y-%m-%d %H:%M:%S") if c.expires_at else None,
                "is_stale": c.is_stale,
                "is_expired": c.is_expired(),
            }
            for c in caches
        ],
        source="debug",
    )


@router.get("/metrics", dependencies=[Depends(check_debug_enabled)])
async def get_latest_metrics(
    market: Optional[str] = None,
    brand: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get latest metric snapshots.
    
    Args:
        market: Optional market filter
        brand: Optional brand filter
        limit: Number of results
        
    Returns:
        List of metrics
    """
    limit = min(limit, 100)
    
    query = select(MetricSnapshot).order_by(desc(MetricSnapshot.collected_at)).limit(limit)
    
    if market:
        query = query.where(MetricSnapshot.market == market)
    if brand:
        query = query.where(MetricSnapshot.brand == brand)
    
    result = await db.execute(query)
    metrics = result.scalars().all()
    
    return success_response(
        data=[
            {
                "id": m.id,
                "market": m.market,
                "brand": m.brand,
                "metric_name": m.metric_name,
                "metric_value": float(m.metric_value),
                "metric_unit": m.metric_unit,
                "collected_at": m.collected_at.strftime("%Y-%m-%d %H:%M:%S"),
                "source_code": m.source_code,
                "raw_payload_id": m.raw_payload_id,
                "is_stale": m.is_stale,
            }
            for m in metrics
        ],
        source="debug",
    )


@router.get("/trace/{trace_id}", dependencies=[Depends(check_debug_enabled)])
async def trace_request(
    trace_id: str,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Trace a request by trace ID.
    
    Args:
        trace_id: Trace ID to search for
        
    Returns:
        All related data for the trace
    """
    # Find raw payload
    payload_result = await db.execute(
        select(RawPayload).where(RawPayload.trace_id == trace_id)
    )
    raw_payload = payload_result.scalar_one_or_none()
    
    # Find related metrics
    metrics = []
    if raw_payload:
        metric_result = await db.execute(
            select(MetricSnapshot).where(MetricSnapshot.raw_payload_id == raw_payload.id)
        )
        metrics = metric_result.scalars().all()
    
    return success_response(
        data={
            "trace_id": trace_id,
            "raw_payload": {
                "id": raw_payload.id,
                "source_code": raw_payload.source_code,
                "received_at": raw_payload.received_at.strftime("%Y-%m-%d %H:%M:%S"),
                "is_valid": raw_payload.is_valid,
                "validation_error": raw_payload.validation_error,
                "payload_json": raw_payload.payload_json,
            } if raw_payload else None,
            "metrics": [
                {
                    "id": m.id,
                    "metric_name": m.metric_name,
                    "metric_value": float(m.metric_value),
                    "market": m.market,
                    "brand": m.brand,
                }
                for m in metrics
            ],
        },
        source="debug",
    )
