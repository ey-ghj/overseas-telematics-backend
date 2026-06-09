"""
Market definition model for market metadata.
"""
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text
from datetime import datetime

from app.models.base import BaseModel


class MarketDefinition(BaseModel):
    """Definition of markets/regions."""
    __tablename__ = "market_definition"
    
    market_code = Column(String(20), unique=True, nullable=False, comment="Market code: EU, UK")
    market_name = Column(String(100), nullable=True, comment="Market name in Chinese")
    market_name_en = Column(String(100), nullable=True, comment="Market name in English")
    region = Column(String(50), nullable=True, comment="Region: Europe")
    country_code = Column(String(10), nullable=True, comment="ISO country code")
    country_name = Column(String(100), nullable=True, comment="Country name in Chinese")
    country_name_en = Column(String(100), nullable=True, comment="Country name in English")
    timezone = Column(String(50), nullable=True, comment="Timezone: Europe/London")
    is_enabled = Column(Boolean, default=True, comment="Whether market is enabled")
    sort_order = Column(Integer, default=0, comment="Sort order for display")
    description = Column(Text, nullable=True, comment="Additional description")
    
    def __repr__(self):
        return f"<MarketDefinition(code={self.market_code}, name={self.market_name})>"
