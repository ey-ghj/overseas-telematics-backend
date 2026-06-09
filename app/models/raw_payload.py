"""
Raw payload model for storing original data.
"""
from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class RawPayload(BaseModel):
    """Store raw data received from data sources for traceability."""
    __tablename__ = "raw_payload"
    
    source_code = Column(String(50), nullable=False, index=True, comment="Data source code")
    source_type = Column(String(20), nullable=False, comment="Data source type")
    payload_json = Column(JSON, nullable=False, comment="Original JSON payload")
    source_ip = Column(String(50), nullable=True, comment="Source IP address")
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True, comment="Time received")
    is_valid = Column(Boolean, default=True, comment="Whether payload passed validation")
    validation_error = Column(Text, nullable=True, comment="Validation error message if any")
    trace_id = Column(String(100), nullable=True, index=True, comment="Trace ID for debugging")
    processed = Column(Boolean, default=False, comment="Whether payload has been processed")
    processed_at = Column(DateTime, nullable=True, comment="Time processed")
    
    # Relationship to metric snapshots
    metric_snapshots = relationship("MetricSnapshot", back_populates="raw_payload_ref")
    
    def __repr__(self):
        return f"<RawPayload(id={self.id}, source={self.source_code}, received_at={self.received_at})>"
