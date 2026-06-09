#!/usr/bin/env python
"""
Database initialization script.
Run this to create tables and load initial data.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.core.database import async_engine, async_session_factory, Base
from app.models import DataSource, MetricDefinition, MarketDefinition, BrandDefinition
from app.datasources.registry import registry
from app.datasources.harbor.adapter import HarborAdapter


async def create_tables():
    """Create all tables."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Tables created")


async def init_data_sources():
    """Initialize data source records."""
    async with async_session_factory() as db:
        # Register Harbor adapter
        registry.register(HarborAdapter())
        
        # Create database records for registered sources
        for adapter in registry.list():
            result = await db.execute(
                select(DataSource).where(DataSource.code == adapter.source_code)
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                source = DataSource(
                    code=adapter.source_code,
                    name=adapter.source_name,
                    source_type=adapter.source_type,
                    description=adapter.description,
                    status="real",
                    is_enabled=True,
                    is_real_data=True,
                )
                db.add(source)
                print(f"✓ Created data source: {adapter.source_code}")
        
        await db.commit()


async def init_metric_definitions():
    """Initialize metric definitions."""
    metrics = [
        {
            "metric_name": "total_activation",
            "metric_display_name": "累计激活量",
            "metric_display_name_en": "Total Activation",
            "metric_category": "activation",
            "metric_unit": "count",
            "description": "车辆累计激活总数",
        },
        {
            "metric_name": "dau",
            "metric_display_name": "日活用户",
            "metric_display_name_en": "Daily Active Users",
            "metric_category": "engagement",
            "metric_unit": "count",
            "description": "每日活跃用户数",
        },
        {
            "metric_name": "peak_online",
            "metric_display_name": "峰值在线",
            "metric_display_name_en": "Peak Online",
            "metric_category": "online",
            "metric_unit": "count",
            "description": "当日在线用户峰值",
        },
        {
            "metric_name": "peak_time",
            "metric_display_name": "峰值时间",
            "metric_display_name_en": "Peak Time",
            "metric_category": "online",
            "metric_unit": "datetime",
            "description": "峰值出现时间",
        },
    ]
    
    async with async_session_factory() as db:
        for m in metrics:
            result = await db.execute(
                select(MetricDefinition).where(MetricDefinition.metric_name == m["metric_name"])
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                definition = MetricDefinition(**m)
                db.add(definition)
                print(f"✓ Created metric definition: {m['metric_name']}")
        
        await db.commit()


async def init_market_definitions():
    """Initialize market definitions."""
    markets = [
        {
            "market_code": "EU",
            "market_name": "欧洲",
            "market_name_en": "Europe",
            "region": "Europe",
            "timezone": "Europe/Brussels",
        },
        {
            "market_code": "UK",
            "market_name": "英国",
            "market_name_en": "United Kingdom",
            "region": "Europe",
            "country_code": "GB",
            "country_name": "United Kingdom",
            "country_name_en": "United Kingdom",
            "timezone": "Europe/London",
        },
        {
            "market_code": "ES",
            "market_name": "西班牙",
            "market_name_en": "Spain",
            "region": "Europe",
            "country_code": "ES",
            "country_name": "Spain",
            "country_name_en": "Spain",
            "timezone": "Europe/Madrid",
        },
        {
            "market_code": "IT",
            "market_name": "意大利",
            "market_name_en": "Italy",
            "region": "Europe",
            "country_code": "IT",
            "country_name": "Italy",
            "country_name_en": "Italy",
            "timezone": "Europe/Rome",
        },
        {
            "market_code": "PL",
            "market_name": "波兰",
            "market_name_en": "Poland",
            "region": "Europe",
            "country_code": "PL",
            "country_name": "Poland",
            "country_name_en": "Poland",
            "timezone": "Europe/Warsaw",
        },
        {
            "market_code": "FR",
            "market_name": "法国",
            "market_name_en": "France",
            "region": "Europe",
            "country_code": "FR",
            "country_name": "France",
            "country_name_en": "France",
            "timezone": "Europe/Paris",
        },
        {
            "market_code": "DE",
            "market_name": "德国",
            "market_name_en": "Germany",
            "region": "Europe",
            "country_code": "DE",
            "country_name": "Germany",
            "country_name_en": "Germany",
            "timezone": "Europe/Berlin",
        },
        {
            "market_code": "NL",
            "market_name": "荷兰",
            "market_name_en": "Netherlands",
            "region": "Europe",
            "country_code": "NL",
            "country_name": "Netherlands",
            "country_name_en": "Netherlands",
            "timezone": "Europe/Amsterdam",
        },
    ]
    
    async with async_session_factory() as db:
        for m in markets:
            result = await db.execute(
                select(MarketDefinition).where(MarketDefinition.market_code == m["market_code"])
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                definition = MarketDefinition(**m)
                db.add(definition)
                print(f"✓ Created market definition: {m['market_code']}")
        
        await db.commit()


async def init_brand_definitions():
    """Initialize brand definitions."""
    brands = [
        {
            "brand_code": "OJ",
            "brand_name": "OJ",
            "brand_name_en": "OJ",
        },
        {
            "brand_code": "EBRO",
            "brand_name": "EBRO",
            "brand_name_en": "EBRO",
        },
    ]
    
    async with async_session_factory() as db:
        for b in brands:
            result = await db.execute(
                select(BrandDefinition).where(BrandDefinition.brand_code == b["brand_code"])
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                definition = BrandDefinition(**b)
                db.add(definition)
                print(f"✓ Created brand definition: {b['brand_code']}")
        
        await db.commit()


async def main():
    """Run all initialization."""
    print("=" * 50)
    print("Initializing Database")
    print("=" * 50)
    
    print("\n[1/5] Creating tables...")
    await create_tables()
    
    print("\n[2/5] Initializing data sources...")
    await init_data_sources()
    
    print("\n[3/5] Initializing metric definitions...")
    await init_metric_definitions()
    
    print("\n[4/5] Initializing market definitions...")
    await init_market_definitions()
    
    print("\n[5/5] Initializing brand definitions...")
    await init_brand_definitions()
    
    print("\n" + "=" * 50)
    print("✓ Database initialization complete!")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
