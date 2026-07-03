"""
Alert service for managing alerts.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, update
import logging

from app.models import AlertEvent

logger = logging.getLogger(__name__)


class AlertService:
    """Service for alert operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_alert(
        self,
        alert_level: str,
        alert_type: str,
        title: str,
        description: Optional[str] = None,
        market: Optional[str] = None,
        source_code: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AlertEvent:
        """
        Create a new alert.
        
        Args:
            alert_level: Alert level (critical, important, warning, info)
            alert_type: Alert type
            title: Alert title
            description: Optional description
            market: Optional related market
            source_code: Optional related data source
            metadata: Optional additional metadata
            
        Returns:
            Created AlertEvent
        """
        import json
        
        alert = AlertEvent(
            alert_level=alert_level,
            alert_type=alert_type,
            title=title,
            description=description,
            market=market,
            source_code=source_code,
            status="active",
            first_seen_at=datetime.utcnow(),
            last_seen_at=datetime.utcnow(),
            alert_metadata=json.dumps(metadata) if metadata else None,
        )
        
        self.db.add(alert)
        await self.db.flush()
        
        logger.warning(f"Created alert: [{alert_level}] {title}")
        return alert
    
    async def get_or_create_alert(
        self,
        alert_type: str,
        title: str,
        market: Optional[str] = None,
        source_code: Optional[str] = None,
        alert_level: str = "warning",
        description: Optional[str] = None,
    ) -> AlertEvent:
        """
        Get existing active alert or create new one.
        
        This prevents duplicate alerts for the same issue.
        
        Args:
            alert_type: Alert type
            title: Alert title
            market: Optional related market
            source_code: Optional related data source
            alert_level: Alert level for new alerts
            description: Optional description
            
        Returns:
            Existing or new AlertEvent
        """
        # Look for existing active alert
        query = select(AlertEvent).where(
            and_(
                AlertEvent.alert_type == alert_type,
                AlertEvent.title == title,
                AlertEvent.status == "active",
            )
        )
        
        if market:
            query = query.where(AlertEvent.market == market)
        if source_code:
            query = query.where(AlertEvent.source_code == source_code)
        
        result = await self.db.execute(query)
        existing = result.scalar_one_or_none()
        
        if existing:
            # Update occurrence
            existing.update_occurrence()
            await self.db.flush()
            logger.debug(f"Updated existing alert: {title}")
            return existing
        
        # Create new alert
        return await self.create_alert(
            alert_level=alert_level,
            alert_type=alert_type,
            title=title,
            description=description,
            market=market,
            source_code=source_code,
        )
    
    async def resolve_alert(
        self,
        alert_id: int,
        resolved_by: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Optional[AlertEvent]:
        """
        Resolve an alert.
        
        Args:
            alert_id: Alert ID
            resolved_by: Who resolved it
            note: Resolution note
            
        Returns:
            Updated AlertEvent or None
        """
        result = await self.db.execute(
            select(AlertEvent).where(AlertEvent.id == alert_id)
        )
        alert = result.scalar_one_or_none()
        
        if alert:
            alert.resolve(resolved_by=resolved_by, note=note)
            await self.db.flush()
            logger.info(f"Resolved alert: {alert.title}")
            return alert
        
        return None
    
    async def get_active_alerts(
        self,
        alert_level: Optional[str] = None,
        market: Optional[str] = None,
        source_code: Optional[str] = None,
        limit: int = 50,
    ) -> List[AlertEvent]:
        """
        Get active alerts.
        
        Args:
            alert_level: Optional level filter
            market: Optional market filter
            source_code: Optional source filter
            limit: Maximum results
            
        Returns:
            List of active AlertEvents
        """
        query = select(AlertEvent).where(AlertEvent.status == "active")
        
        if alert_level:
            query = query.where(AlertEvent.alert_level == alert_level)
        if market:
            query = query.where(AlertEvent.market == market)
        if source_code:
            query = query.where(AlertEvent.source_code == source_code)
        
        query = query.order_by(desc(AlertEvent.last_seen_at)).limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_alert_counts(self) -> Dict[str, int]:
        """
        Get alert counts by level.
        
        Returns:
            Dictionary of level -> count
        """
        result = await self.db.execute(
            select(
                AlertEvent.alert_level,
                func.count(AlertEvent.id)
            )
            .where(AlertEvent.status == "active")
            .group_by(AlertEvent.alert_level)
        )
        
        counts = {
            "critical": 0,
            "important": 0,
            "warning": 0,
            "info": 0,
            "total": 0,
        }
        
        for row in result:
            counts[row[0]] = row[1]
            counts["total"] += row[1]
        
        return counts
    
    async def check_stale_data_alert(
        self,
        source_code: str,
        minutes_since_update: float,
        threshold: float = 30.0,
    ) -> Optional[AlertEvent]:
        """
        Check and create alert for stale data.
        
        Args:
            source_code: Data source code
            minutes_since_update: Minutes since last update
            threshold: Stale threshold in minutes
            
        Returns:
            Created alert or None
        """
        if minutes_since_update <= threshold:
            return None
        
        return await self.get_or_create_alert(
            alert_type="data_stale",
            title=f"Data source {source_code} is stale",
            description=f"No data received for {minutes_since_update:.1f} minutes (threshold: {threshold} minutes)",
            source_code=source_code,
            alert_level="warning" if minutes_since_update < 60 else "important",
        )
    
    async def check_zero_value_alert(
        self,
        metric_name: str,
        market: str,
        brand: str,
    ) -> Optional[AlertEvent]:
        """
        Check and create alert for zero metric value.
        
        Args:
            metric_name: Metric name
            market: Market code
            brand: Brand code
            
        Returns:
            Created alert or None
        """
        return await self.get_or_create_alert(
            alert_type="zero_value",
            title=f"{metric_name} is zero for {brand} in {market}",
            description=f"Metric {metric_name} reported zero value, which may indicate a data collection issue",
            market=market,
            alert_level="warning",
        )
    
    async def resolve_stale_alerts(self, source_code: str) -> int:
        """
        Resolve stale alerts when data is received again.
        
        Args:
            source_code: Data source code
            
        Returns:
            Number of alerts resolved
        """
        result = await self.db.execute(
            select(AlertEvent).where(
                and_(
                    AlertEvent.source_code == source_code,
                    AlertEvent.alert_type == "data_stale",
                    AlertEvent.status == "active",
                )
            )
        )
        alerts = result.scalars().all()
        
        for alert in alerts:
            alert.resolve(resolved_by="system", note="Data received again")
        
        await self.db.flush()
        
        if alerts:
            logger.info(f"Resolved {len(alerts)} stale alerts for {source_code}")
        
        return len(alerts)


# Import func for get_alert_counts
from sqlalchemy import func
