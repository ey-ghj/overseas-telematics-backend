"""
Dashboard service for aggregating dashboard data.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func
import logging

from app.models import MetricSnapshot, DataSource, AlertEvent
from app.services.cache_service import CacheService
from app.services.metric_service import MetricService

logger = logging.getLogger(__name__)


class DashboardService:
    """Service for dashboard data aggregation."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.cache_service = CacheService(db)
        self.metric_service = MetricService(db)
    
    async def get_overview(self, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get dashboard overview data.
        
        Args:
            use_cache: Whether to use cached data
            
        Returns:
            Overview data dictionary
        """
        cache_key = "dashboard_overview"
        
        # Try cache first
        if use_cache:
            cached = await self.cache_service.get(cache_key)
            if cached:
                logger.debug("Returning cached overview")
                return cached
        
        # Calculate from metrics
        now = datetime.utcnow()
        
        # Get latest metrics
        metrics = await self.metric_service.get_latest_metrics(hours=1)
        
        if not metrics:
            return {
                "total_activation": 0,
                "oj_dau": 0,
                "ebro_dau": 0,
                "peak_online": 0,
                "peak_online_time": None,
                "active_market_count": 0,
                "data_updated_at": None,
                "data_status": "no_data",
            }
        
        # Aggregate metrics
        overview = {
            "total_activation": 0,
            "oj_dau": 0,
            "ebro_dau": 0,
            "peak_online": 0,
            "peak_online_time": None,
            "active_market_count": 0,
            "open_issue_count": 0,
            "server_health_score": 100.0,
            "task_health_score": 100.0,
            "data_updated_at": None,
            "data_status": "real",
        }
        
        markets = set()
        latest_time = None
        
        for metric in metrics:
            if metric.metric_name == "total_activation" and metric.brand == "OJ":
                overview["total_activation"] = float(metric.metric_value)
            elif metric.metric_name == "dau" and metric.brand == "OJ":
                overview["oj_dau"] = float(metric.metric_value)
            elif metric.metric_name == "dau" and metric.brand == "EBRO":
                overview["ebro_dau"] = float(metric.metric_value)
            elif metric.metric_name == "peak_online":
                overview["peak_online"] = float(metric.metric_value)
            elif metric.metric_name == "peak_time":
                overview["peak_online_time"] = str(metric.metric_value)
            
            markets.add(metric.market)
            
            if latest_time is None or metric.collected_at > latest_time:
                latest_time = metric.collected_at
        
        overview["active_market_count"] = len(markets)
        overview["data_updated_at"] = latest_time.strftime("%Y-%m-%d %H:%M:%S") if latest_time else None
        
        # Get open issue count
        alert_result = await self.db.execute(
            select(func.count(AlertEvent.id)).where(AlertEvent.status == "active")
        )
        overview["open_issue_count"] = alert_result.scalar() or 0
        
        # Cache the result
        await self.cache_service.set(cache_key, overview)
        
        return overview
    
    async def get_trends(
        self,
        metric: str = "dau",
        days: int = 7,
        market: Optional[str] = None,
        brand: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get trend data.
        
        Args:
            metric: Metric name
            days: Number of days
            market: Optional market filter
            brand: Optional brand filter
            
        Returns:
            List of trend data points
        """
        cache_key = f"dashboard_trends_{metric}_{market or 'all'}_{brand or 'all'}_{days}d"
        
        # Try cache
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached
        
        # Get trends from metric service
        trends = await self.metric_service.get_metric_trends(
            metric_name=metric,
            days=days,
            market=market,
            brand=brand,
        )
        
        # Cache result
        await self.cache_service.set(cache_key, trends, ttl_seconds=300)
        
        return trends
    
    async def get_map_data(self, region: str = "europe") -> List[Dict[str, Any]]:
        """
        Get map data for a region.
        
        Args:
            region: Region name
            
        Returns:
            List of country data
        """
        cache_key = f"dashboard_map_{region}"
        
        # Try cache
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached
        
        # Get latest metrics
        metrics = await self.metric_service.get_latest_metrics(hours=1)
        
        if not metrics:
            return []
        
        # Aggregate by country/market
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
                    "health_score": 100.0,
                    "data_status": "real",
                }
            
            if m.metric_name == "total_activation":
                country_data[country]["activation"] = float(m.metric_value)
            elif m.metric_name == "dau":
                country_data[country]["dau"] = max(country_data[country]["dau"], float(m.metric_value))
            elif m.metric_name == "peak_online":
                country_data[country]["online"] = float(m.metric_value)
        
        result = list(country_data.values())
        
        # Cache result
        await self.cache_service.set(cache_key, result, ttl_seconds=300)
        
        return result
    
    async def get_market_ranking(
        self,
        sort_by: str = "activation",
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get market ranking.
        
        Args:
            sort_by: Metric to sort by
            limit: Number of results
            
        Returns:
            List of ranked markets
        """
        metrics = await self.metric_service.get_latest_metrics(
            metric_names=[sort_by],
            hours=1,
        )
        
        if not metrics:
            return []
        
        # Group by market and get latest value
        market_values = {}
        for m in metrics:
            key = (m.market, m.brand)
            if key not in market_values or m.collected_at > market_values[key]["collected_at"]:
                market_values[key] = {
                    "market": m.market,
                    "brand": m.brand,
                    "metric_value": float(m.metric_value),
                    "collected_at": m.collected_at,
                }
        
        # Sort and rank
        sorted_markets = sorted(
            market_values.values(),
            key=lambda x: x["metric_value"],
            reverse=True,
        )[:limit]
        
        ranking = []
        for i, m in enumerate(sorted_markets, 1):
            ranking.append({
                "rank": i,
                "market": m["market"],
                "brand": m["brand"],
                "metric_name": sort_by,
                "metric_value": m["metric_value"],
            })
        
        return ranking
    
    async def get_datasources_status(self) -> List[Dict[str, Any]]:
        """
        Get all data sources status.
        
        Returns:
            List of data source status
        """
        result = await self.db.execute(select(DataSource))
        sources = result.scalars().all()
        
        status_list = []
        for source in sources:
            # Check if stale
            is_stale = False
            if source.last_success_at:
                minutes_since = (datetime.utcnow() - source.last_success_at).total_seconds() / 60
                is_stale = minutes_since > 30
            elif not source.last_failed_at:
                is_stale = True
            
            status_list.append({
                "code": source.code,
                "name": source.name,
                "type": source.source_type,
                "status": source.status,
                "is_enabled": source.is_enabled,
                "is_real_data": source.is_real_data,
                "last_success_at": source.last_success_at.strftime("%Y-%m-%d %H:%M:%S") if source.last_success_at else None,
                "last_failed_at": source.last_failed_at.strftime("%Y-%m-%d %H:%M:%S") if source.last_failed_at else None,
                "last_error_message": source.last_error_message,
                "is_stale": is_stale,
            })
        
        return status_list
    
    async def refresh_all_caches(self) -> Dict[str, bool]:
        """
        Refresh all dashboard caches.
        
        Returns:
            Dictionary of cache key -> success
        """
        results = {}
        
        try:
            await self.get_overview(use_cache=False)
            results["overview"] = True
        except Exception as e:
            logger.error(f"Failed to refresh overview cache: {e}")
            results["overview"] = False
        
        try:
            await self.get_map_data("europe")
            results["map_europe"] = True
        except Exception as e:
            logger.error(f"Failed to refresh map cache: {e}")
            results["map_europe"] = False
        
        try:
            await self.get_datasources_status()
            results["datasources"] = True
        except Exception as e:
            logger.error(f"Failed to refresh datasources cache: {e}")
            results["datasources"] = False
        
        logger.info(f"Cache refresh completed: {results}")
        return results
