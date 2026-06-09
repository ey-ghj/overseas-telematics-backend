"""
Metric definition model for metric metadata.
"""
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text
from datetime import datetime

from app.models.base import BaseModel


class MetricDefinition(BaseModel):
    """Definition of metrics for consistent naming and categorization."""
    __tablename__ = "metric_definition"
    
    metric_name = Column(String(100), unique=True, nullable=False, comment="Metric identifier")
    metric_display_name = Column(String(200), nullable=True, comment="Human-readable name")
    metric_display_name_en = Column(String(200), nullable=True, comment="English display name")
    metric_category = Column(String(50), nullable=True, comment="Category: activation/online/dau/health")
    metric_unit = Column(String(20), nullable=True, comment="Unit: count/percentage/ms")
    value_type = Column(String(20), default="number", comment="Value type: number/string/boolean")
    description = Column(Text, nullable=True, comment="Metric description")
    description_en = Column(Text, nullable=True, comment="English description")
    is_enabled = Column(Boolean, default=True, comment="Whether metric is enabled")
    sort_order = Column(Integer, default=0, comment="Sort order for display")
    
    def __repr__(self):
        return f"<MetricDefinition(name={self.metric_name}, category={self.metric_category})>"
