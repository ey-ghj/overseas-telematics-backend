"""
Pydantic schemas for Harbor data validation.
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class HarborDataSchema(BaseModel):
    """Schema for Harbor data payload."""
    oj_total_activation: int = Field(..., description="OJ cumulative activations")
    oj_dau: int = Field(..., description="OJ daily active users")
    ebro_dau: int = Field(..., description="EBRO daily active users")
    oj_peak_online: Optional[int] = Field(default=None, description="OJ peak online count")
    oj_peak_time: Optional[str] = Field(default=None, description="OJ peak online time")
    
    @field_validator('oj_total_activation', 'oj_dau', 'ebro_dau')
    @classmethod
    def validate_positive(cls, v):
        if v < 0:
            raise ValueError('Value must be non-negative')
        return v


class HarborPayloadSchema(BaseModel):
    """Schema for Harbor webhook payload."""
    source: str = Field(..., description="Data source identifier")
    type: str = Field(..., description="Data type")
    send_time: str = Field(..., description="Data send timestamp")
    data: HarborDataSchema = Field(..., description="Metric data")
    
    @field_validator('send_time')
    @classmethod
    def validate_send_time(cls, v):
        # Allow various timestamp formats
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
        except (ValueError, TypeError):
            try:
                datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                raise ValueError('Invalid timestamp format')
        return v


class HarborWebhookRequest(BaseModel):
    """Schema for Harbor webhook request."""
    source: str
    type: str
    send_time: str
    data: dict
    
    class Config:
        json_schema_extra = {
            "example": {
                "source": "harbor",
                "type": "telematics_metrics",
                "send_time": "2026-06-09T16:32:28Z",
                "data": {
                    "oj_total_activation": 112486,
                    "oj_dau": 85781,
                    "ebro_dau": 5615,
                    "oj_peak_online": 21540,
                    "oj_peak_time": "14:30:00"
                }
            }
        }
