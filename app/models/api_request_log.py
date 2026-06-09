"""
API request log model for tracking API usage.
"""
from sqlalchemy import Column, String, Integer, DateTime, Numeric
from datetime import datetime

from app.models.base import BaseModel


class ApiRequestLog(BaseModel):
    """Log of API requests for monitoring and analytics."""
    __tablename__ = "api_request_log"
    
    path = Column(String(500), nullable=False, index=True, comment="Request path")
    method = Column(String(10), nullable=False, comment="HTTP method")
    status_code = Column(Integer, nullable=False, index=True, comment="HTTP status code")
    duration_ms = Column(Numeric(10, 2), nullable=False, comment="Request duration in milliseconds")
    client_ip = Column(String(50), nullable=True, comment="Client IP address")
    user_agent = Column(String(500), nullable=True, comment="User agent string")
    request_size = Column(Integer, nullable=True, comment="Request body size in bytes")
    response_size = Column(Integer, nullable=True, comment="Response body size in bytes")
    trace_id = Column(String(100), nullable=True, index=True, comment="Trace ID for request tracking")
    error_message = Column(String(1000), nullable=True, comment="Error message if any")
    user_id = Column(String(100), nullable=True, comment="User ID if authenticated")
    
    def __repr__(self):
        return f"<ApiRequestLog(method={self.method}, path={self.path}, status={self.status_code})>"
    
    def to_dict(self):
        """Convert to dictionary."""
        data = super().to_dict()
        if self.duration_ms is not None:
            data["duration_ms"] = float(self.duration_ms)
        return data
