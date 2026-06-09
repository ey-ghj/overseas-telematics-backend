"""
APScheduler configuration for scheduled jobs.
"""
import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.memory import MemoryJobStore

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler: Optional[AsyncIOScheduler] = None


def get_scheduler() -> AsyncIOScheduler:
    """Get or create scheduler instance."""
    global scheduler
    
    if scheduler is None:
        scheduler = AsyncIOScheduler(
            jobstores={
                'default': MemoryJobStore()
            },
            job_defaults={
                'coalesce': True,
                'max_instances': 1,
                'misfire_grace_time': 60,
            }
        )
    
    return scheduler


async def start_scheduler():
    """Start the scheduler."""
    if not settings.SCHEDULER_ENABLED:
        logger.info("Scheduler is disabled")
        return
    
    sched = get_scheduler()
    
    if sched.running:
        logger.warning("Scheduler already running")
        return
    
    # Add jobs
    from app.jobs.collect_harbor_job import collect_harbor_data
    from app.jobs.refresh_cache_job import refresh_dashboard_cache
    from app.jobs.health_check_job import check_data_sources_health
    
    # Harbor data collection - every 5 minutes
    sched.add_job(
        collect_harbor_data,
        trigger=IntervalTrigger(minutes=5),
        id='collect_harbor',
        name='Collect Harbor Data',
        replace_existing=True,
    )
    
    # Dashboard cache refresh - every 1 minute
    sched.add_job(
        refresh_dashboard_cache,
        trigger=IntervalTrigger(minutes=1),
        id='refresh_cache',
        name='Refresh Dashboard Cache',
        replace_existing=True,
    )
    
    # Data source health check - every 5 minutes
    sched.add_job(
        check_data_sources_health,
        trigger=IntervalTrigger(minutes=5),
        id='health_check',
        name='Check Data Sources Health',
        replace_existing=True,
    )
    
    # Start scheduler
    sched.start()
    logger.info(f"Scheduler started with {len(sched.get_jobs())} jobs")


async def stop_scheduler():
    """Stop the scheduler."""
    global scheduler
    
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")


def get_scheduler_status() -> dict:
    """Get scheduler status."""
    sched = get_scheduler()
    
    jobs = []
    for job in sched.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            "trigger": str(job.trigger),
        })
    
    return {
        "running": sched.running if sched else False,
        "enabled": settings.SCHEDULER_ENABLED,
        "job_count": len(jobs),
        "jobs": jobs,
    }
