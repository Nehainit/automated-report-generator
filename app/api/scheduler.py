"""Report scheduling using APScheduler."""

from datetime import datetime
from typing import Callable
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.models import ReportConfig, ScheduleFrequency
from app.reports import ReportBuilder
from app.delivery import DeliveryManager


class ReportScheduler:
    """Manage scheduled report generation."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._jobs: dict[str, str] = {}  # config_name -> job_id
        self.delivery_manager = DeliveryManager()

    def start(self) -> None:
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()

    def stop(self) -> None:
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()

    def schedule_report(
        self,
        config: ReportConfig,
        on_complete: Callable | None = None,
        on_error: Callable | None = None,
    ) -> str:
        """
        Schedule a report for periodic generation.

        Args:
            config: Report configuration
            on_complete: Callback when report is generated
            on_error: Callback when report generation fails

        Returns:
            Job ID
        """
        # Remove existing job for this config if any
        if config.name in self._jobs:
            self.unschedule_report(config.name)

        # Create cron trigger based on frequency
        trigger = self._get_trigger(config.schedule)

        # Create job
        job = self.scheduler.add_job(
            self._generate_report,
            trigger=trigger,
            args=[config, on_complete, on_error],
            id=f"report_{config.name}",
            name=f"Generate {config.name}",
            replace_existing=True,
        )

        self._jobs[config.name] = job.id
        return job.id

    def unschedule_report(self, config_name: str) -> bool:
        """Remove a scheduled report."""
        if config_name in self._jobs:
            job_id = self._jobs.pop(config_name)
            self.scheduler.remove_job(job_id)
            return True
        return False

    def get_scheduled_reports(self) -> list[dict]:
        """Get list of scheduled reports."""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger),
            })
        return jobs

    def run_now(self, config: ReportConfig) -> None:
        """Run a report immediately."""
        self.scheduler.add_job(
            self._generate_report,
            args=[config, None, None],
            id=f"manual_{config.name}_{datetime.now().timestamp()}",
        )

    def _get_trigger(self, frequency: ScheduleFrequency) -> CronTrigger:
        """Get cron trigger for frequency."""
        if frequency == ScheduleFrequency.DAILY:
            # Every day at 8 AM
            return CronTrigger(hour=8, minute=0)

        elif frequency == ScheduleFrequency.WEEKLY:
            # Every Monday at 8 AM
            return CronTrigger(day_of_week="mon", hour=8, minute=0)

        elif frequency == ScheduleFrequency.MONTHLY:
            # First day of month at 8 AM
            return CronTrigger(day=1, hour=8, minute=0)

        else:
            # Manual - run once per year (effectively disabled)
            return CronTrigger(month=12, day=31, hour=23, minute=59)

    async def _generate_report(
        self,
        config: ReportConfig,
        on_complete: Callable | None,
        on_error: Callable | None,
    ) -> None:
        """Generate a scheduled report."""
        try:
            builder = ReportBuilder(config)
            report = builder.build()

            # Deliver report
            self.delivery_manager.deliver_report(
                report,
                config,
                summary="",  # Could include executive summary
            )

            if on_complete:
                on_complete(report)

        except Exception as e:
            print(f"Scheduled report failed: {e}")

            # Send error notification
            self.delivery_manager.send_error_notification(
                config.name,
                str(e),
                config,
            )

            if on_error:
                on_error(e)
