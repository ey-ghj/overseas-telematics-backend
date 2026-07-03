#!/usr/bin/env python
"""
Seed a couple of real MetricSnapshot + AlertEvent rows so the aggregate
endpoint's real-data overlay path can be exercised end-to-end.
Idempotent enough for local dev: just inserts fresh rows each run.
"""
import asyncio
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import async_session_factory
from app.models import MetricSnapshot, AlertEvent


async def main():
    now = datetime.utcnow()
    async with async_session_factory() as db:
        db.add_all([
            MetricSnapshot(market="EU", brand="OJ", metric_name="total_activation",
                           metric_value=123456, metric_unit="count",
                           collected_at=now, source_code="harbor"),
            MetricSnapshot(market="EU", brand="OJ", metric_name="dau",
                           metric_value=90123, metric_unit="count",
                           collected_at=now, source_code="harbor"),
            MetricSnapshot(market="EU", brand="EBRO", metric_name="dau",
                           metric_value=6001, metric_unit="count",
                           collected_at=now, source_code="harbor"),
            MetricSnapshot(market="EU", brand="OJ", metric_name="peak_online",
                           metric_value=22222, metric_unit="count",
                           collected_at=now, source_code="harbor"),
        ])
        db.add(AlertEvent(
            alert_level="critical", alert_type="data_stale",
            title="Harbor feed delayed", description="No push received in 45m",
            market="UK", source_code="harbor", status="active",
            first_seen_at=now, last_seen_at=now, occurrence_count=3,
        ))
        await db.commit()
    print("Seeded demo metrics + 1 active alert.")


if __name__ == "__main__":
    asyncio.run(main())
