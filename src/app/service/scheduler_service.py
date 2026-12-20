"""Background scheduler for file-pulling operations."""

import logging
import signal
import time
from threading import Lock
from types import FrameType
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from typing_extensions import Self

from src.app.config.app_config import AppConfig
from src.app.service.pulling_service import PullingService


class SchedulerService(BackgroundScheduler):
    """Singleton scheduler for file-pulling operations."""

    _instance: "SchedulerService | None" = None
    _initialized = False
    _instance_lock = Lock()

    def __new__(
        cls,
        app_config: AppConfig | None = None,
        **options: Any,
    ) -> Self:
        """Create and initialize the singleton instance.

        The instance is published only after successful initialization.
        Failed initialization attempts can therefore be retried.
        """
        with cls._instance_lock:
            if cls._instance is not None:
                return cls._instance

            if app_config is None:
                raise ValueError("app_config is required on first initialization.")

            instance = super().__new__(cls)
            cls._initialized = False

            instance._initialize(app_config, options)

            cls._instance = instance
            cls._initialized = True
            return instance

    def __init__(
        self,
        app_config: AppConfig | None = None,
        **options: Any,
    ) -> None:
        """Prevent repeated initialization of the singleton instance."""
        # Initialization is performed atomically in __new__.

    def _initialize(
        self,
        app_config: AppConfig,
        options: dict[str, Any],
    ) -> None:
        """Initialize APScheduler and register the pulling job.

        Args:
            app_config: Application configuration.
            options: Additional APScheduler configuration options.
        """
        super().__init__(**options)

        self.log = logging.getLogger(
            f"{self.__class__.__module__}.{self.__class__.__name__}"
        )
        self.app_config = app_config
        self.pulling_service = PullingService(app_config)
        self._stop_requested = False

        cron_expression = app_config.properties["scheduler"]["cron"]
        trigger = self.create_trigger(cron_expression)

        self.add_job(
            self.task,
            trigger=trigger,
            id="pulling_task",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        self.log.info("Scheduler initialized successfully.")

    def task(self) -> None:
        """Execute the scheduled file-pulling operation."""
        self.log.info("Starting scheduler. Checking for files to download.")
        self.pulling_service.execute()

    def create_trigger(self, cron: str) -> CronTrigger:
        """Create a CronTrigger from a five- or six-field cron expression.

        Five-field expressions use the standard crontab format.
        Six-field expressions additionally support seconds.

        Args:
            cron: Cron expression defining the execution schedule.

        Returns:
            Configured APScheduler CronTrigger.

        Raises:
            ValueError: If the cron expression is invalid.
        """
        if not isinstance(cron, str) or not cron.strip():
            raise ValueError(f"Cron expression incorrect: {cron!r}")

        cron = cron.strip()
        self.log.info("Cron expression: %s", cron)

        parts = cron.split()

        if len(parts) == 5:
            return CronTrigger.from_crontab(cron, timezone="UTC")

        if len(parts) == 6:
            second, minute, hour, day, month, day_of_week = parts

            return CronTrigger(
                second=second,
                minute=minute,
                hour=hour,
                day=day,
                month=month,
                day_of_week=day_of_week,
                timezone="UTC",
            )

        raise ValueError(f"Cron expression incorrect: {cron!r}")

    def _handle_stop(
        self,
        signum: int,
        frame: FrameType | None,
    ) -> None:
        """Request scheduler shutdown after receiving an OS signal.

        Args:
            signum: Received operating system signal number.
            frame: Current execution frame supplied by the signal handler.
        """
        self.log.info("Shutdown signal received: %s", signum)
        self._stop_requested = True

    def execute_main_thread(self) -> None:
        """Run the scheduler until an operating system signal is received."""
        signal.signal(signal.SIGTERM, self._handle_stop)
        signal.signal(signal.SIGINT, self._handle_stop)

        try:
            scheduler_running = self.running
        except AttributeError:
            scheduler_running = False

        if not scheduler_running:
            self.start()

        self.log.info("Scheduler started.")

        try:
            while not self._stop_requested:
                time.sleep(2)
        finally:
            self.log.info("Shutting down scheduler.")
            self.shutdown()
