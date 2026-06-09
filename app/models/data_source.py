"""
Data source model for tracking data sources.
"""
from sqlalchemy import Column, String, Boolean, Text, DateTime, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class DataSource(BaseModel):
    """Data source configuration and status."""
    __tablename__ = "data_source"
    
    code = Column(String(50), unique=True, nullable=False, index=True, comment="Data source code")
    name = Column(String(100), nullable=False, comment="Data source name")
    source_type = Column(String(20), nullable=False, comment="Type: webhook/file/api/script/database")
    status = Column(String(20), default="real", comment="Status: real/disabled/testing/mock/unavailable")
    is_enabled = Column(Boolean, default=True, comment="Whether data source is enabled")
    is_real_data = Column(Boolean, default=True, comment="Whether data source provides real data")
    environment = Column(String(20), default="production", comment="Environment: production/staging/development")
    description = Column(Text, nullable=True, comment="Data source description")
    config_json = Column(JSON, nullable=True, comment="Additional configuration")
    last_success_at = Column(DateTime, nullable=True, comment="Last successful collection time")
    last_failed_at = Column(DateTime, nullable=True, comment="Last failed collection time")
    last_error_message = Column(Text, nullable=True, comment="Last error message")
    last_error_trace_id = Column(String(100), nullable=True, comment="Last error trace ID")
    
    def __repr__(self):
        return f"<DataSource(code={self.code}, status={self.status})>"
    
    def to_dict(self):
        """Convert to dictionary with computed fields."""
        data = super().to_dict()
        # Calculate if data is stale (no update for 30 minutes)
        if self.last_success_at:
            minutes_since_update = (datetime.utcnow() - self.last_success_at).total_seconds() / 60
            data["is_stale"] = minutes_since_update > 30
        else:
            data["is_stale"] = True
        return data
