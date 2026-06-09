"""
Job to collect data from Harbor data source.
"""
import logging
from datetime import datetime
import traceback

from app.core.database import async_session_factory
from app.datasources.registry import registry
from app.models import DataSource, RawPayload, MetricSnapshot
from app.services.datasource_service import DataSourceService
from app.services.alert_service import AlertService

logger = logging.getLogger(__name__)


async def collect_harbor_data():
    """
    Collect data from Harbor data source.
    
    This job:
    1. Reads the latest.json file
    2. Validates the data
    3. Saves raw payload
    4. Parses and saves metrics
    5. Updates data source status
    """
    logger.info("Starting Harbor data collection job")
    
    async with async_session_factory() as db:
        try:
            # Get Harbor adapter
            adapter = registry.get("harbor")
            if not adapter:
                logger.error("Harbor adapter not registered")
                return
            
            # Initialize services
            ds_service = DataSourceService(db)
            alert_service = AlertService(db)
            
            # Collect data from file
            try:
                raw_data = await adapter.collect()
            except Exception as e:
                logger.error(f"Failed to collect Harbor data: {e}")
                await ds_service.record_failure("harbor", str(e))
                await db.commit()
                return
            
            # Validate data
            if not adapter.validate(raw_data):
                error_msg = adapter.get_validation_error(raw_data)
                logger.warning(f"Harbor data validation failed: {error_msg}")
                
                # Save invalid payload
                raw = RawPayload(
                    source_code="harbor",
                    source_type="file",
                    payload_json=raw_data,
                    is_valid=False,
                    validation_error=error_msg,
                )
                db.add(raw)
                await ds_service.record_failure("harbor", error_msg)
                await db.commit()
                return
            
            # Save valid raw payload
            raw = RawPayload(
                source_code="harbor",
                source_type="file",
                payload_json=raw_data,
                is_valid=True,
                processed=False,
            )
            db.add(raw)
            await db.flush()  # Get the ID
            
            # Parse and normalize metrics
            parsed_metrics = adapter.parse(raw_data)
            
            # Save metrics
            for parsed in parsed_metrics:
                normalized = adapter.normalize(parsed)
                
                metric = MetricSnapshot(
                    market=normalized['market'],
                    brand=normalized['brand'],
                    metric_name=normalized['metric_name'],
                    metric_value=normalized['metric_value'],
                    metric_unit=normalized.get('metric_unit'),
                    collected_at=normalized.get('collected_at', datetime.utcnow()),
                    source_code="harbor",
                    raw_payload_id=raw.id,
                )
                db.add(metric)
            
            # Mark payload as processed
            raw.processed = True
            raw.processed_at = datetime.utcnow()
            
            # Update data source status
            await ds_service.record_success("harbor")
            
            # Resolve any stale alerts
            await alert_service.resolve_stale_alerts("harbor")
            
            await db.commit()
            
            logger.info(f"Harbor data collection completed: {len(parsed_metrics)} metrics saved")
            
        except Exception as e:
            logger.error(f"Harbor data collection job failed: {e}")
            logger.error(traceback.format_exc())
            await db.rollback()
