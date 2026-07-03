"""
Alert event model for tracking alerts.
"""
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text
from datetime import datetime

from app.models.base import BaseModel


class AlertEvent(BaseModel):
    """Alert events for monitoring and notification."""
    __tablename__ = "alert_event"
    
    alert_level = Column(String(20), nullable=False, index=True, comment="Alert level: critical/important/warning/info")
    alert_type = Column(String(50), nullable=False, comment="Alert type: data_stale/validation_error/etc")
    title = Column(String(200), nullable=False, comment="Alert title")
    description = Column(Text, nullable=True, comment="Alert description")
    market = Column(String(50), nullable=True, index=True, comment="Related market")
    source_code = Column(String(50), nullable=True, index=True, comment="Related data source")
    status = Column(String(20), default="active", nullable=False, comment="Status: active/resolved/dismissed")
    first_seen_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="First occurrence time")
    last_seen_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Most recent occurrence time")
    resolved_at = Column(DateTime, nullable=True, comment="Time resolved")
    resolved_by = Column(String(100), nullable=True, comment="Who resolved the alert")
    resolution_note = Column(Text, nullable=True, comment="Resolution note")
    occurrence_count = Column(Integer, default=1, comment="Number of times this alert occurred")
    # NOTE: attribute renamed to `alert_metadata` because `metadata` is reserved
    # by the SQLAlchemy Declarative API; the DB column stays "metadata".
    alert_metadata = Column("metadata", Text, nullable=True, comment="Additional JSON metadata")
    
    def __repr__(self):
        return f"<AlertEvent(id={self.id}, level={self.alert_level}, title={self.title}, status={self.status})>"
    
    def resolve(self, resolved_by: str = None, note: str = None):
        """Mark alert as resolved."""
        self.status = "resolved"
        self.resolved_at = datetime.utcnow()
        self.resolved_by = resolved_by
        self.resolution_note = note
    
    def update_occurrence(self):
        """Update occurrence count and last seen time."""
        self.occurrence_count += 1
        self.last_seen_at = datetime.utcnow()
