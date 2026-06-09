"""
Metric snapshot model for standardized metrics.
"""
from decimal import Decimal
from sqlalchemy import Column, String, Boolean, Integer, DateTime, ForeignKey, Numeric, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class MetricSnapshot(BaseModel):
    """Standardized metric snapshot from various data sources."""
    __tablename__ = "metric_snapshot"
    
    market = Column(String(50), nullable=False, index=True, comment="Market: EU, UK, etc.")
    region = Column(String(50), nullable=True, comment="Region within market")
    country_code = Column(String(10), nullable=True, index=True, comment="Country code: UK, ES, IT, etc.")
    country_name = Column(String(100), nullable=True, comment="Country name")
    brand = Column(String(50), nullable=False, index=True, comment="Brand: OJ, EBRO, etc.")
    metric_name = Column(String(100), nullable=False, index=True, comment="Metric name")
    metric_value = Column(Numeric(20, 2), nullable=False, comment="Metric value")
    metric_unit = Column(String(20), nullable=True, comment="Unit: count, percentage, etc.")
    collected_at = Column(DateTime, nullable=False, index=True, comment="Time metric was collected")
    source_code = Column(String(50), nullable=False, index=True, comment="Data source code")
    raw_payload_id = Column(Integer, ForeignKey("raw_payload.id"), nullable=True, comment="Reference to raw payload")
    is_stale = Column(Boolean, default=False, comment="Whether metric is stale")
    extra_data = Column(Text, nullable=True, comment="Additional JSON data")
    
    # Relationship to raw payload
    raw_payload_ref = relationship("RawPayload", back_populates="metric_snapshots")
    
    def __repr__(self):
        return f"<MetricSnapshot(metric={self.metric_name}, value={self.metric_value}, market={self.market}, brand={self.brand})>"
    
    def to_dict(self):
        """Convert to dictionary with numeric conversion."""
        data = super().to_dict()
        if self.metric_value is not None:
            data["metric_value"] = float(self.metric_value)
        return data
