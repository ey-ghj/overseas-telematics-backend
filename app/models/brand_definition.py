"""
Brand definition model for brand metadata.
"""
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text
from datetime import datetime

from app.models.base import BaseModel


class BrandDefinition(BaseModel):
    """Definition of brands."""
    __tablename__ = "brand_definition"
    
    brand_code = Column(String(20), unique=True, nullable=False, comment="Brand code: OJ, EBRO")
    brand_name = Column(String(100), nullable=True, comment="Brand name in Chinese")
    brand_name_en = Column(String(100), nullable=True, comment="Brand name in English")
    is_enabled = Column(Boolean, default=True, comment="Whether brand is enabled")
    sort_order = Column(Integer, default=0, comment="Sort order for display")
    description = Column(Text, nullable=True, comment="Additional description")
    
    def __repr__(self):
        return f"<BrandDefinition(code={self.brand_code}, name={self.brand_name})>"
