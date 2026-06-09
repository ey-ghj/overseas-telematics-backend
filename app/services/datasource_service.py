"""
Data source service for managing data sources.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import logging

from app.models import DataSource, RawPayload
from app.datasources.registry import registry

logger = logging.getLogger(__name__)


class DataSourceService:
    """Service for data source operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_or_create(
        self,
        code: str,
        name: str,
        source_type: str,
        description: Optional[str] = None,
        is_real_data: bool = True,
    ) -> DataSource:
        """
        Get or create a data source record.
        
        Args:
            code: Data source code
            name: Data source name
            source_type: Type (webhook, file, api, etc.)
            description: Optional description
            is_real_data: Whether it provides real data
            
        Returns:
            DataSource record
        """
        result = await self.db.execute(
            select(DataSource).where(DataSource.code == code)
        )
        source = result.scalar_one_or_none()
        
        if source:
            return source
        
        # Create new
        source = DataSource(
            code=code,
            name=name,
            source_type=source_type,
            description=description,
            status="real" if is_real_data else "mock",
            is_enabled=True,
            is_real_data=is_real_data,
        )
        self.db.add(source)
        await self.db.flush()
        
        logger.info(f"Created data source: {code}")
        return source
    
    async def get_by_code(self, code: str) -> Optional[DataSource]:
        """
        Get data source by code.
        
        Args:
            code: Data source code
            
        Returns:
            DataSource or None
        """
        result = await self.db.execute(
            select(DataSource).where(DataSource.code == code)
        )
        return result.scalar_one_or_none()
    
    async def list_all(self, enabled_only: bool = False) -> List[DataSource]:
        """
        List all data sources.
        
        Args:
            enabled_only: Only return enabled sources
            
        Returns:
            List of DataSources
        """
        query = select(DataSource)
        
        if enabled_only:
            query = query.where(DataSource.is_enabled == True)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update_status(
        self,
        code: str,
        status: Optional[str] = None,
        last_success: bool = True,
        error_message: Optional[str] = None,
    ) -> Optional[DataSource]:
        """
        Update data source status.
        
        Args:
            code: Data source code
            status: Optional new status
            last_success: Whether last operation succeeded
            error_message: Error message if failed
            
        Returns:
            Updated DataSource or None
        """
        source = await self.get_by_code(code)
        
        if not source:
            return None
        
        now = datetime.utcnow()
        
        if status:
            source.status = status
        
        if last_success:
            source.last_success_at = now
            source.last_error_message = None
        else:
            source.last_failed_at = now
            source.last_error_message = error_message
        
        await self.db.flush()
        
        return source
    
    async def record_success(self, code: str) -> Optional[DataSource]:
        """
        Record a successful data collection.
        
        Args:
            code: Data source code
            
        Returns:
            Updated DataSource
        """
        return await self.update_status(code, last_success=True)
    
    async def record_failure(
        self,
        code: str,
        error_message: str,
    ) -> Optional[DataSource]:
        """
        Record a failed data collection.
        
        Args:
            code: Data source code
            error_message: Error message
            
        Returns:
            Updated DataSource
        """
        return await self.update_status(
            code,
            last_success=False,
            error_message=error_message,
        )
    
    async def enable(self, code: str) -> bool:
        """
        Enable a data source.
        
        Args:
            code: Data source code
            
        Returns:
            True if enabled
        """
        source = await self.get_by_code(code)
        if source:
            source.is_enabled = True
            await self.db.flush()
            logger.info(f"Enabled data source: {code}")
            return True
        return False
    
    async def disable(self, code: str) -> bool:
        """
        Disable a data source.
        
        Args:
            code: Data source code
            
        Returns:
            True if disabled
        """
        source = await self.get_by_code(code)
        if source:
            source.is_enabled = False
            await self.db.flush()
            logger.info(f"Disabled data source: {code}")
            return True
        return False
    
    async def check_stale(
        self,
        code: str,
        threshold_minutes: float = 30.0,
    ) -> Dict[str, Any]:
        """
        Check if data source is stale.
        
        Args:
            code: Data source code
            threshold_minutes: Stale threshold
            
        Returns:
            Stale check result
        """
        source = await self.get_by_code(code)
        
        if not source:
            return {
                "code": code,
                "is_stale": True,
                "minutes_since_update": None,
                "threshold": threshold_minutes,
                "reason": "not_found",
            }
        
        if not source.last_success_at:
            return {
                "code": code,
                "is_stale": True,
                "minutes_since_update": None,
                "threshold": threshold_minutes,
                "reason": "never_updated",
            }
        
        minutes_since = (datetime.utcnow() - source.last_success_at).total_seconds() / 60
        
        return {
            "code": code,
            "is_stale": minutes_since > threshold_minutes,
            "minutes_since_update": minutes_since,
            "threshold": threshold_minutes,
            "last_success_at": source.last_success_at.strftime("%Y-%m-%d %H:%M:%S"),
        }
    
    async def get_recent_payloads(
        self,
        code: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get recent payloads for a data source.
        
        Args:
            code: Data source code
            limit: Maximum results
            
        Returns:
            List of payload info
        """
        result = await self.db.execute(
            select(RawPayload)
            .where(RawPayload.source_code == code)
            .order_by(RawPayload.received_at.desc())
            .limit(limit)
        )
        payloads = result.scalars().all()
        
        return [
            {
                "id": p.id,
                "received_at": p.received_at.strftime("%Y-%m-%d %H:%M:%S"),
                "is_valid": p.is_valid,
                "validation_error": p.validation_error,
                "trace_id": p.trace_id,
                "source_ip": p.source_ip,
            }
            for p in payloads
        ]
    
    async def initialize_registered_sources(self) -> int:
        """
        Initialize database records for all registered adapters.
        
        Returns:
            Number of sources initialized
        """
        adapters = registry.list()
        count = 0
        
        for adapter in adapters:
            await self.get_or_create(
                code=adapter.source_code,
                name=adapter.source_name,
                source_type=adapter.source_type,
                description=adapter.description,
            )
            count += 1
        
        await self.db.commit()
        
        logger.info(f"Initialized {count} data sources")
        return count
