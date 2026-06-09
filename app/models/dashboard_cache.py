"""
Dashboard cache model for pre-aggregated data.
"""
from sqlalchemy import Column, String, Boolean, Integer, DateTime, JSON, Text
from datetime import datetime

from app.models.base import BaseModel


class DashboardCache(BaseModel):
    """Pre-aggregated dashboard data for fast API response."""
    __tablename__ = "dashboard_cache"
    
    cache_key = Column(String(100), unique=True, nullable=False, index=True, comment="Cache key")
    cache_json = Column(JSON, nullable=False, comment="Cached JSON data")
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Time cache was updated")
    expires_at = Column(DateTime, nullable=True, comment="Time cache expires")
    is_stale = Column(Boolean, default=False, comment="Whether cache is stale")
    source_summary = Column(JSON, nullable=True, comment="Summary of data sources used")
    cache_version = Column(String(20), default="v1", comment="Cache version for compatibility")
    
    def __repr__(self):
        return f"<DashboardCache(key={self.cache_key}, updated_at={self.updated_at})>"
    
    def is_expired(self) -> bool:
        """Check if cache is expired."""
        if self.expires_at:
            return datetime.utcnow() > self.expires_at
        return False
