"""
Metric service for handling metric operations.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func
from decimal import Decimal
import logging

from app.models import MetricSnapshot, RawPayload, MetricDefinition, MarketDefinition, BrandDefinition

logger = logging.getLogger(__name__)


class MetricService:
    """Service for metric operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def save_metric(
        self,
        metric_name: str,
        metric_value: float,
        market: str,
        brand: str,
        source_code: str,
        raw_payload_id: Optional[int] = None,
        metric_unit: Optional[str] = None,
        country_code: Optional[str] = None,
        country_name: Optional[str] = None,
        region: Optional[str] = None,
        collected_at: Optional[datetime] = None,
    ) -> MetricSnapshot:
        """
        Save a metric snapshot.
        
        Args:
            metric_name: Name of the metric
            metric_value: Value of the metric
            market: Market code
            brand: Brand code
            source_code: Data source code
            raw_payload_id: Optional reference to raw payload
            metric_unit: Optional unit
            country_code: Optional country code
            country_name: Optional country name
            region: Optional region
            collected_at: Collection time (defaults to now)
            
        Returns:
            Created MetricSnapshot
        """
        metric = MetricSnapshot(
            metric_name=metric_name,
            metric_value=Decimal(str(metric_value)),
            market=market,
            brand=brand,
            source_code=source_code,
            raw_payload_id=raw_payload_id,
            metric_unit=metric_unit,
            country_code=country_code,
            country_name=country_name,
            region=region,
            collected_at=collected_at or datetime.utcnow(),
        )
        
        self.db.add(metric)
        await self.db.flush()
        
        logger.debug(f"Saved metric: {metric_name}={metric_value} for {market}/{brand}")
        return metric
    
    async def save_metrics_batch(
        self,
        metrics: List[Dict[str, Any]],
        source_code: str,
        raw_payload_id: Optional[int] = None,
    ) -> List[MetricSnapshot]:
        """
        Save multiple metrics in batch.
        
        Args:
            metrics: List of metric dictionaries
            source_code: Data source code
            raw_payload_id: Optional reference to raw payload
            
        Returns:
            List of created MetricSnapshots
        """
        saved = []
        for m in metrics:
            metric = await self.save_metric(
                metric_name=m['metric_name'],
                metric_value=m['metric_value'],
                market=m.get('market', 'EU'),
                brand=m.get('brand', 'UNKNOWN'),
                source_code=source_code,
                raw_payload_id=raw_payload_id,
                metric_unit=m.get('metric_unit'),
                country_code=m.get('country_code'),
                country_name=m.get('country_name'),
                region=m.get('region'),
                collected_at=m.get('collected_at'),
            )
            saved.append(metric)
        
        logger.info(f"Saved {len(saved)} metrics from {source_code}")
        return saved
    
    async def get_latest_metrics(
        self,
        metric_names: Optional[List[str]] = None,
        market: Optional[str] = None,
        brand: Optional[str] = None,
        hours: int = 1,
    ) -> List[MetricSnapshot]:
        """
        Get latest metrics within time range.
        
        Args:
            metric_names: Optional list of metric names to filter
            market: Optional market filter
            brand: Optional brand filter
            hours: Hours to look back (default 1)
            
        Returns:
            List of MetricSnapshots
        """
        now = datetime.utcnow()
        start_time = now - timedelta(hours=hours)
        
        query = select(MetricSnapshot).where(
            MetricSnapshot.collected_at >= start_time
        )
        
        if metric_names:
            query = query.where(MetricSnapshot.metric_name.in_(metric_names))
        if market:
            query = query.where(MetricSnapshot.market == market)
        if brand:
            query = query.where(MetricSnapshot.brand == brand)
        
        query = query.order_by(desc(MetricSnapshot.collected_at))
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_metric_trends(
        self,
        metric_name: str,
        days: int = 7,
        market: Optional[str] = None,
        brand: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get metric trends over time.
        
        Args:
            metric_name: Metric name
            days: Number of days
            market: Optional market filter
            brand: Optional brand filter
            
        Returns:
            List of trend data points
        """
        now = datetime.utcnow()
        start_time = now - timedelta(days=days)
        
        query = select(MetricSnapshot).where(
            and_(
                MetricSnapshot.metric_name == metric_name,
                MetricSnapshot.collected_at >= start_time,
            )
        )
        
        if market:
            query = query.where(MetricSnapshot.market == market)
        if brand:
            query = query.where(MetricSnapshot.brand == brand)
        
        query = query.order_by(MetricSnapshot.collected_at)
        
        result = await self.db.execute(query)
        metrics = result.scalars().all()
        
        return [
            {
                "date": m.collected_at.strftime("%Y-%m-%d"),
                "datetime": m.collected_at.strftime("%Y-%m-%d %H:%M:%S"),
                "value": float(m.metric_value),
                "market": m.market,
                "brand": m.brand,
            }
            for m in metrics
        ]
    
    async def get_metric_aggregation(
        self,
        metric_name: str,
        aggregation: str = "sum",
        market: Optional[str] = None,
        brand: Optional[str] = None,
        hours: int = 24,
    ) -> Dict[str, Any]:
        """
        Get aggregated metric value.
        
        Args:
            metric_name: Metric name
            aggregation: Aggregation type (sum, avg, max, min)
            market: Optional market filter
            brand: Optional brand filter
            hours: Hours to look back
            
        Returns:
            Aggregation result
        """
        now = datetime.utcnow()
        start_time = now - timedelta(hours=hours)
        
        query = select(MetricSnapshot).where(
            and_(
                MetricSnapshot.metric_name == metric_name,
                MetricSnapshot.collected_at >= start_time,
            )
        )
        
        if market:
            query = query.where(MetricSnapshot.market == market)
        if brand:
            query = query.where(MetricSnapshot.brand == brand)
        
        result = await self.db.execute(query)
        metrics = result.scalars().all()
        
        if not metrics:
            return {
                "metric_name": metric_name,
                "aggregation": aggregation,
                "value": None,
                "count": 0,
            }
        
        values = [float(m.metric_value) for m in metrics]
        
        if aggregation == "sum":
            value = sum(values)
        elif aggregation == "avg":
            value = sum(values) / len(values)
        elif aggregation == "max":
            value = max(values)
        elif aggregation == "min":
            value = min(values)
        else:
            value = values[0]
        
        return {
            "metric_name": metric_name,
            "aggregation": aggregation,
            "value": value,
            "count": len(values),
        }
    
    async def mark_stale_metrics(self, stale_threshold_minutes: int = 30) -> int:
        """
        Mark metrics as stale if older than threshold.
        
        Args:
            stale_threshold_minutes: Minutes threshold for stale data
            
        Returns:
            Number of metrics marked as stale
        """
        now = datetime.utcnow()
        stale_time = now - timedelta(minutes=stale_threshold_minutes)
        
        query = select(MetricSnapshot).where(
            and_(
                MetricSnapshot.collected_at < stale_time,
                MetricSnapshot.is_stale == False,
            )
        )
        
        result = await self.db.execute(query)
        stale_metrics = result.scalars().all()
        
        for metric in stale_metrics:
            metric.is_stale = True
        
        await self.db.flush()
        
        if stale_metrics:
            logger.info(f"Marked {len(stale_metrics)} metrics as stale")
        
        return len(stale_metrics)
    
    async def get_metric_by_raw_payload(self, raw_payload_id: int) -> List[MetricSnapshot]:
        """
        Get all metrics derived from a raw payload.
        
        Args:
            raw_payload_id: Raw payload ID
            
        Returns:
            List of MetricSnapshots
        """
        result = await self.db.execute(
            select(MetricSnapshot).where(MetricSnapshot.raw_payload_id == raw_payload_id)
        )
        return list(result.scalars().all())
