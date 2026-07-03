"""
Dashboard API endpoints.
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from datetime import datetime, timedelta
import logging

from app.core.database import get_async_session
from app.core.response import success_response, no_data_response
from app.core.config import settings
from app.models import MetricSnapshot, DataSource, DashboardCache
from app.services.dashboard_aggregate_service import (
    build_dashboard_data,
    VALID_SCOPES,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/overview")
async def get_overview(db: AsyncSession = Depends(get_async_session)):
    """
    Get dashboard overview data.
    
    Returns aggregated KPIs including:
    - Total activation
    - DAU (OJ and EBRO)
    - Peak online
    - Active markets count
    - Health scores
    """
    cache_key = "dashboard_overview"
    
    # Try to get from cache first
    cache_result = await db.execute(
        select(DashboardCache).where(DashboardCache.cache_key == cache_key)
    )
    cache = cache_result.scalar_one_or_none()
    
    if cache and not cache.is_expired() and not cache.is_stale:
        return success_response(
            data=cache.cache_json,
            source="cache",
            updated_at=cache.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
            data_status="real" if cache.cache_json.get("data_status") != "no_data" else "no_data",
        )
    
    # Calculate from metrics if no cache
    now = datetime.utcnow()
    
    # Get latest metrics
    result = await db.execute(
        select(MetricSnapshot)
        .where(MetricSnapshot.collected_at >= now - timedelta(hours=1))
        .order_by(desc(MetricSnapshot.collected_at))
    )
    metrics = result.scalars().all()
    
    if not metrics:
        return no_data_response(
            reason="no_data",
            source="metric_snapshot",
        )
    
    # Aggregate metrics
    overview_data = {
        "total_activation": 0,
        "oj_dau": 0,
        "ebro_dau": 0,
        "peak_online": 0,
        "peak_online_time": None,
        "active_market_count": 0,
        "data_updated_at": None,
        "data_status": "real",
    }
    
    markets = set()
    latest_time = None
    
    for metric in metrics:
        if metric.metric_name == "total_activation" and metric.brand == "OJ":
            overview_data["total_activation"] = float(metric.metric_value)
        elif metric.metric_name == "dau" and metric.brand == "OJ":
            overview_data["oj_dau"] = float(metric.metric_value)
        elif metric.metric_name == "dau" and metric.brand == "EBRO":
            overview_data["ebro_dau"] = float(metric.metric_value)
        elif metric.metric_name == "peak_online":
            overview_data["peak_online"] = float(metric.metric_value)
        
        markets.add(metric.market)
        
        if latest_time is None or metric.collected_at > latest_time:
            latest_time = metric.collected_at
    
    overview_data["active_market_count"] = len(markets)
    overview_data["data_updated_at"] = latest_time.strftime("%Y-%m-%d %H:%M:%S") if latest_time else None
    
    return success_response(
        data=overview_data,
        source="metric_snapshot",
        updated_at=latest_time.strftime("%Y-%m-%d %H:%M:%S") if latest_time else None,
        data_status="real",
    )


@router.get("/trends")
async def get_trends(
    metric: str = Query(default="dau", description="Metric name: dau, activation, online"),
    market: Optional[str] = Query(default=None, description="Market filter"),
    brand: Optional[str] = Query(default=None, description="Brand filter"),
    days: int = Query(default=7, ge=1, le=90, description="Number of days"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get trend data for a specific metric.
    
    Args:
        metric: Metric name (dau, activation, online)
        market: Optional market filter
        brand: Optional brand filter
        days: Number of days (1-90)
        
    Returns:
        Time series data for the metric
    """
    cache_key = f"dashboard_trends_{metric}_{market or 'all'}_{brand or 'all'}_{days}d"
    
    # Try cache first
    cache_result = await db.execute(
        select(DashboardCache).where(DashboardCache.cache_key == cache_key)
    )
    cache = cache_result.scalar_one_or_none()
    
    if cache and not cache.is_expired():
        return success_response(
            data=cache.cache_json,
            source="cache",
            updated_at=cache.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        )
    
    # Query metrics
    now = datetime.utcnow()
    start_time = now - timedelta(days=days)
    
    query = select(MetricSnapshot).where(
        and_(
            MetricSnapshot.metric_name == metric,
            MetricSnapshot.collected_at >= start_time,
        )
    )
    
    if market:
        query = query.where(MetricSnapshot.market == market)
    if brand:
        query = query.where(MetricSnapshot.brand == brand)
    
    query = query.order_by(MetricSnapshot.collected_at)
    
    result = await db.execute(query)
    metrics = result.scalars().all()
    
    if not metrics:
        return no_data_response(
            reason="no_data",
            source="metric_snapshot",
        )
    
    trends = []
    for m in metrics:
        trends.append({
            "date": m.collected_at.strftime("%Y-%m-%d"),
            "value": float(m.metric_value),
            "market": m.market,
            "brand": m.brand,
            "metric": m.metric_name,
        })
    
    return success_response(
        data=trends,
        source="metric_snapshot",
        updated_at=now.strftime("%Y-%m-%d %H:%M:%S"),
    )


@router.get("/map")
async def get_map_data(
    region: str = Query(default="europe", description="Region: europe"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get map data for a region.
    
    Args:
        region: Region name (europe)
        
    Returns:
        Country-level data for the map
    """
    cache_key = f"dashboard_map_{region}"
    
    # Try cache first
    cache_result = await db.execute(
        select(DashboardCache).where(DashboardCache.cache_key == cache_key)
    )
    cache = cache_result.scalar_one_or_none()
    
    if cache and not cache.is_expired():
        return success_response(
            data=cache.cache_json,
            source="cache",
            updated_at=cache.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        )
    
    # Query country-level metrics
    now = datetime.utcnow()
    
    result = await db.execute(
        select(MetricSnapshot)
        .where(MetricSnapshot.collected_at >= now - timedelta(hours=1))
        .order_by(desc(MetricSnapshot.collected_at))
    )
    metrics = result.scalars().all()
    
    if not metrics:
        return no_data_response(
            reason="no_data",
            source="metric_snapshot",
        )
    
    # Aggregate by country
    country_data = {}
    for m in metrics:
        country = m.country_code or m.market
        if country not in country_data:
            country_data[country] = {
                "country_code": country,
                "country_name": m.country_name or m.market,
                "activation": 0,
                "dau": 0,
                "online": 0,
                "issue_count": 0,
                "health_score": 100,
                "data_status": "real",
            }
        
        if m.metric_name == "total_activation":
            country_data[country]["activation"] = float(m.metric_value)
        elif m.metric_name == "dau":
            country_data[country]["dau"] = max(country_data[country]["dau"], float(m.metric_value))
        elif m.metric_name == "peak_online":
            country_data[country]["online"] = float(m.metric_value)
    
    return success_response(
        data=list(country_data.values()),
        source="metric_snapshot",
        updated_at=now.strftime("%Y-%m-%d %H:%M:%S"),
    )


@router.get("/market-ranking")
async def get_market_ranking(
    metric: str = Query(default="activation", description="Sort by metric"),
    limit: int = Query(default=10, ge=1, le=50, description="Number of results"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get market ranking data.
    
    Args:
        metric: Metric to sort by
        limit: Number of results
        
    Returns:
        Ranked list of markets
    """
    now = datetime.utcnow()
    
    result = await db.execute(
        select(MetricSnapshot)
        .where(MetricSnapshot.collected_at >= now - timedelta(hours=1))
        .order_by(desc(MetricSnapshot.metric_value))
        .limit(limit)
    )
    metrics = result.scalars().all()
    
    if not metrics:
        return no_data_response(
            reason="no_data",
            source="metric_snapshot",
        )
    
    ranking = []
    for m in metrics:
        ranking.append({
            "rank": len(ranking) + 1,
            "market": m.market,
            "country_code": m.country_code,
            "country_name": m.country_name,
            "brand": m.brand,
            "metric_name": m.metric_name,
            "metric_value": float(m.metric_value),
        })
    
    return success_response(
        data=ranking,
        source="metric_snapshot",
        updated_at=now.strftime("%Y-%m-%d %H:%M:%S"),
    )


@router.get("/alerts")
async def get_alerts(
    level: Optional[str] = Query(default=None, description="Filter by level: critical, important, warning, info"),
    market: Optional[str] = Query(default=None, description="Filter by market"),
    limit: int = Query(default=20, ge=1, le=100, description="Number of results"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get alert list.
    
    Args:
        level: Optional alert level filter
        market: Optional market filter
        limit: Number of results
        
    Returns:
        List of alerts
    """
    from app.models import AlertEvent
    
    query = select(AlertEvent).where(AlertEvent.status == "active")
    
    if level:
        query = query.where(AlertEvent.alert_level == level)
    if market:
        query = query.where(AlertEvent.market == market)
    
    query = query.order_by(desc(AlertEvent.last_seen_at)).limit(limit)
    
    result = await db.execute(query)
    alerts = result.scalars().all()
    
    if not alerts:
        return success_response(
            data=[],
            source="alert_event",
            message="No active alerts",
        )
    
    alert_list = []
    for alert in alerts:
        alert_list.append({
            "id": alert.id,
            "level": alert.alert_level,
            "type": alert.alert_type,
            "title": alert.title,
            "description": alert.description,
            "market": alert.market,
            "source_code": alert.source_code,
            "status": alert.status,
            "first_seen_at": alert.first_seen_at.strftime("%Y-%m-%d %H:%M:%S"),
            "last_seen_at": alert.last_seen_at.strftime("%Y-%m-%d %H:%M:%S"),
            "occurrence_count": alert.occurrence_count,
        })
    
    return success_response(
        data=alert_list,
        source="alert_event",
    )


@router.get("/{scope}")
async def get_dashboard_by_scope(
    scope: str,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Aggregated dashboard payload for the Vue frontend.

    Returns the full `DashboardData` structure (camelCase) for a given scope:
    one of `global`, `uk`, `europe`. Real metrics/alerts are overlaid on top
    of a stable baseline when available; otherwise the baseline is returned
    with `data_status = "fallback"` so the dashboard always renders.

    NOTE: This route is declared last so the explicit endpoints above
    (/overview, /trends, /map, /market-ranking, /alerts) take precedence.
    """
    if scope not in VALID_SCOPES:
        return no_data_response(
            reason="error",
            source="dashboard_aggregate",
        )

    data = await build_dashboard_data(db, scope)
    data_status = data.pop("_data_status", "fallback")

    return success_response(
        data=data,
        source="dashboard_aggregate",
        data_status=data_status,
        is_stale=(data_status == "fallback"),
    )
