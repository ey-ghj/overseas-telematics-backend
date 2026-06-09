"""
Pydantic schemas for Dashboard API responses.
"""
from typing import Optional, List, Any
from datetime import datetime
from pydantic import BaseModel, Field


class OverviewData(BaseModel):
    """Dashboard overview data."""
    total_activation: int = Field(default=0, description="Total activations")
    oj_dau: int = Field(default=0, description="OJ DAU")
    ebro_dau: int = Field(default=0, description="EBRO DAU")
    peak_online: int = Field(default=0, description="Peak online count")
    peak_online_time: Optional[str] = Field(default=None, description="Peak online time")
    active_market_count: int = Field(default=0, description="Active markets count")
    open_issue_count: Optional[int] = Field(default=0, description="Open issues count")
    server_health_score: Optional[float] = Field(default=100.0, description="Server health score")
    task_health_score: Optional[float] = Field(default=100.0, description="Task health score")
    data_updated_at: Optional[str] = Field(default=None, description="Data update time")
    data_status: str = Field(default="real", description="Data status")


class TrendDataPoint(BaseModel):
    """Single data point in trend data."""
    date: str = Field(..., description="Date (YYYY-MM-DD)")
    value: float = Field(..., description="Metric value")
    market: Optional[str] = Field(default=None, description="Market")
    brand: Optional[str] = Field(default=None, description="Brand")
    metric: str = Field(..., description="Metric name")


class CountryMapData(BaseModel):
    """Country data for map display."""
    country_code: str = Field(..., description="Country code")
    country_name: str = Field(..., description="Country name")
    activation: int = Field(default=0, description="Activation count")
    dau: int = Field(default=0, description="DAU")
    online: int = Field(default=0, description="Online count")
    issue_count: int = Field(default=0, description="Open issues")
    health_score: float = Field(default=100.0, description="Health score")
    data_status: str = Field(default="real", description="Data status")


class MarketRankingItem(BaseModel):
    """Market ranking item."""
    rank: int = Field(..., description="Ranking position")
    market: str = Field(..., description="Market code")
    country_code: Optional[str] = Field(default=None, description="Country code")
    country_name: Optional[str] = Field(default=None, description="Country name")
    brand: Optional[str] = Field(default=None, description="Brand")
    metric_name: str = Field(..., description="Metric name")
    metric_value: float = Field(..., description="Metric value")


class AlertItem(BaseModel):
    """Alert item."""
    id: int = Field(..., description="Alert ID")
    level: str = Field(..., description="Alert level: critical/important/warning/info")
    type: str = Field(..., description="Alert type")
    title: str = Field(..., description="Alert title")
    description: Optional[str] = Field(default=None, description="Alert description")
    market: Optional[str] = Field(default=None, description="Related market")
    source_code: Optional[str] = Field(default=None, description="Related data source")
    status: str = Field(..., description="Alert status")
    first_seen_at: str = Field(..., description="First seen time")
    last_seen_at: str = Field(..., description="Last seen time")
    occurrence_count: int = Field(default=1, description="Occurrence count")


class DataSourceStatus(BaseModel):
    """Data source status."""
    code: str = Field(..., description="Data source code")
    name: str = Field(..., description="Data source name")
    type: str = Field(..., description="Data source type")
    description: Optional[str] = Field(default=None, description="Description")
    status: str = Field(default="unknown", description="Status")
    is_enabled: bool = Field(default=True, description="Is enabled")
    is_real_data: bool = Field(default=True, description="Is real data")
    last_success_at: Optional[str] = Field(default=None, description="Last success time")
    last_failed_at: Optional[str] = Field(default=None, description="Last failed time")
    last_error_message: Optional[str] = Field(default=None, description="Last error")
    is_stale: bool = Field(default=False, description="Is data stale")
