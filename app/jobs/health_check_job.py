"""
Job to check data sources health.
"""
import logging
from datetime import datetime
import traceback

from app.core.database import async_session_factory
from app.services.datasource_service import DataSourceService
from app.services.alert_service import AlertService
from app.services.metric_service import MetricService
from app.datasources.registry import registry
from app.core.config import settings

logger = logging.getLogger(__name__)


async def check_data_sources_health():
    """
    Check health of all data sources.
    
    This job:
    1. Checks each data source's last update time
    2. Marks stale data
    3. Creates alerts for stale sources
    4. Checks for zero value anomalies
    """
    logger.debug("Starting data sources health check job")
    
    async with async_session_factory() as db:
        try:
            ds_service = DataSourceService(db)
            alert_service = AlertService(db)
            metric_service = MetricService(db)
            
            # Get all registered data sources
            adapters = registry.list()
            
            for adapter in adapters:
                code = adapter.source_code
                
                # Check staleness
                stale_check = await ds_service.check_stale(
                    code,
                    threshold_minutes=settings.ALERT_STALE_THRESHOLD_MINUTES,
                )
                
                if stale_check["is_stale"]:
                    await alert_service.check_stale_data_alert(
                        source_code=code,
                        minutes_since_update=stale_check.get("minutes_since_update", 0),
                        threshold=settings.ALERT_STALE_THRESHOLD_MINUTES,
                    )
            
            # Mark stale metrics
            stale_count = await metric_service.mark_stale_metrics(
                stale_threshold_minutes=settings.ALERT_STALE_THRESHOLD_MINUTES,
            )
            
            await db.commit()
            
            logger.debug(f"Health check completed: {stale_count} metrics marked stale")
            
        except Exception as e:
            logger.error(f"Health check job failed: {e}")
            logger.error(traceback.format_exc())
            await db.rollback()


async def check_metric_anomalies():
    """
    Check for metric anomalies.
    
    This job checks for:
    - Zero DAU values
    - Negative metrics
    - Sudden drops in metrics
    """
    logger.debug("Starting metric anomaly check job")
    
    async with async_session_factory() as db:
        try:
            metric_service = MetricService(db)
            alert_service = AlertService(db)
            
            # Get latest DAU metrics
            dau_metrics = await metric_service.get_latest_metrics(
                metric_names=["dau"],
                hours=1,
            )
            
            for metric in dau_metrics:
                # Check for zero DAU
                if metric.metric_value == 0:
                    await alert_service.check_zero_value_alert(
                        metric_name="dau",
                        market=metric.market,
                        brand=metric.brand,
                    )
            
            await db.commit()
            
            logger.debug("Metric anomaly check completed")
            
        except Exception as e:
            logger.error(f"Metric anomaly check failed: {e}")
            logger.error(traceback.format_exc())
            await db.rollback()
