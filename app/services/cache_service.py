"""
Cache service for managing dashboard cache.
"""
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
import json
import logging

from app.models import DashboardCache
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """Service for dashboard cache operations."""
    
    # Predefined cache keys
    CACHE_KEYS = [
        "dashboard_overview",
        "dashboard_trends_dau_7d",
        "dashboard_trends_dau_30d",
        "dashboard_trends_activation_30d",
        "dashboard_map_europe",
        "dashboard_alerts_latest",
        "dashboard_datasources_status",
    ]
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Get cached data by key.
        
        Args:
            cache_key: Cache key
            
        Returns:
            Cached data or None
        """
        result = await self.db.execute(
            select(DashboardCache).where(DashboardCache.cache_key == cache_key)
        )
        cache = result.scalar_one_or_none()
        
        if not cache:
            return None
        
        if cache.is_expired():
            logger.debug(f"Cache expired: {cache_key}")
            return None
        
        return cache.cache_json
    
    async def set(
        self,
        cache_key: str,
        data: Dict[str, Any],
        ttl_seconds: Optional[int] = None,
        source_summary: Optional[Dict[str, Any]] = None,
    ) -> DashboardCache:
        """
        Set cache data.
        
        Args:
            cache_key: Cache key
            data: Data to cache
            ttl_seconds: Time to live in seconds
            source_summary: Summary of data sources used
            
        Returns:
            Created/Updated DashboardCache
        """
        now = datetime.utcnow()
        ttl = ttl_seconds or settings.CACHE_TTL_SECONDS
        
        # Check if cache exists
        result = await self.db.execute(
            select(DashboardCache).where(DashboardCache.cache_key == cache_key)
        )
        cache = result.scalar_one_or_none()
        
        if cache:
            # Update existing
            cache.cache_json = data
            cache.updated_at = now
            cache.expires_at = now + timedelta(seconds=ttl)
            cache.is_stale = False
            cache.source_summary = source_summary
        else:
            # Create new
            cache = DashboardCache(
                cache_key=cache_key,
                cache_json=data,
                updated_at=now,
                expires_at=now + timedelta(seconds=ttl),
                source_summary=source_summary,
            )
            self.db.add(cache)
        
        await self.db.flush()
        
        logger.debug(f"Cache set: {cache_key}, expires in {ttl}s")
        return cache
    
    async def delete(self, cache_key: str) -> bool:
        """
        Delete cache by key.
        
        Args:
            cache_key: Cache key
            
        Returns:
            True if deleted
        """
        result = await self.db.execute(
            delete(DashboardCache).where(DashboardCache.cache_key == cache_key)
        )
        await self.db.flush()
        
        deleted = result.rowcount > 0
        if deleted:
            logger.debug(f"Cache deleted: {cache_key}")
        
        return deleted
    
    async def refresh(self, cache_key: str, data: Dict[str, Any]) -> DashboardCache:
        """
        Refresh cache with new data.
        
        Args:
            cache_key: Cache key
            data: New data
            
        Returns:
            Updated DashboardCache
        """
        return await self.set(cache_key, data)
    
    async def mark_stale(self, cache_key: str) -> bool:
        """
        Mark cache as stale.
        
        Args:
            cache_key: Cache key
            
        Returns:
            True if marked
        """
        result = await self.db.execute(
            select(DashboardCache).where(DashboardCache.cache_key == cache_key)
        )
        cache = result.scalar_one_or_none()
        
        if cache:
            cache.is_stale = True
            await self.db.flush()
            logger.debug(f"Cache marked stale: {cache_key}")
            return True
        
        return False
    
    async def mark_all_stale(self) -> int:
        """
        Mark all caches as stale.
        
        Returns:
            Number of caches marked
        """
        result = await self.db.execute(
            select(DashboardCache)
        )
        caches = result.scalars().all()
        
        for cache in caches:
            cache.is_stale = True
        
        await self.db.flush()
        
        logger.info(f"Marked {len(caches)} caches as stale")
        return len(caches)
    
    async def clear_expired(self) -> int:
        """
        Clear all expired caches.
        
        Returns:
            Number of caches cleared
        """
        now = datetime.utcnow()
        
        result = await self.db.execute(
            delete(DashboardCache).where(DashboardCache.expires_at < now)
        )
        await self.db.flush()
        
        cleared = result.rowcount
        if cleared > 0:
            logger.info(f"Cleared {cleared} expired caches")
        
        return cleared
    
    async def get_all_cache_status(self) -> List[Dict[str, Any]]:
        """
        Get status of all caches.
        
        Returns:
            List of cache status
        """
        result = await self.db.execute(
            select(DashboardCache)
        )
        caches = result.scalars().all()
        
        status = []
        for cache in caches:
            status.append({
                "cache_key": cache.cache_key,
                "updated_at": cache.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                "expires_at": cache.expires_at.strftime("%Y-%m-%d %H:%M:%S") if cache.expires_at else None,
                "is_stale": cache.is_stale,
                "is_expired": cache.is_expired(),
            })
        
        return status
    
    async def get_cache_info(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Get cache information without data.
        
        Args:
            cache_key: Cache key
            
        Returns:
            Cache info or None
        """
        result = await self.db.execute(
            select(DashboardCache).where(DashboardCache.cache_key == cache_key)
        )
        cache = result.scalar_one_or_none()
        
        if not cache:
            return None
        
        return {
            "cache_key": cache.cache_key,
            "updated_at": cache.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
            "expires_at": cache.expires_at.strftime("%Y-%m-%d %H:%M:%S") if cache.expires_at else None,
            "is_stale": cache.is_stale,
            "is_expired": cache.is_expired(),
            "source_summary": cache.source_summary,
            "cache_version": cache.cache_version,
        }
