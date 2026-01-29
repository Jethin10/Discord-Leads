"""Scheduler for automated pipeline runs."""

from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from src.config import get_settings
from src.workers.pipeline import run_pipeline, run_daily_digest


class DCIntelScheduler:
    """Scheduler for DC-Intel automated tasks."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.settings = get_settings()

    def setup(self):
        """Set up scheduled jobs."""
        interval_hours = self.settings.scrape_interval_hours
        
        # Main discovery pipeline - runs every N hours
        self.scheduler.add_job(
            run_pipeline,
            trigger=IntervalTrigger(hours=interval_hours),
            id="discovery_pipeline",
            name="Discovery Pipeline",
            replace_existing=True,
            next_run_time=datetime.now(),  # Run immediately on start
        )
        logger.info(f"Scheduled discovery pipeline every {interval_hours} hours")

        # Daily digest - runs every day at 9 AM UTC
        self.scheduler.add_job(
            run_daily_digest,
            trigger=CronTrigger(hour=9, minute=0),
            id="daily_digest",
            name="Daily Digest",
            replace_existing=True,
        )
        logger.info("Scheduled daily digest at 9:00 AM UTC")

    def start(self):
        """Start the scheduler."""
        self.setup()
        self.scheduler.start()
        logger.info("Scheduler started")

    def stop(self):
        """Stop the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

    def get_jobs(self) -> list:
        """Get list of scheduled jobs."""
        return [
            {
                "id": job.id,
                "name": job.name,
                "next_run": str(job.next_run_time),
                "trigger": str(job.trigger),
            }
            for job in self.scheduler.get_jobs()
        ]


# Global scheduler instance
scheduler = DCIntelScheduler()
