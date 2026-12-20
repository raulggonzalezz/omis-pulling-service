import logging
import signal
import time

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.app.config.app_config import AppConfig
from src.app.service.pulling_service import PullingService


class SchedulerService(BackgroundScheduler):
    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, app_config: AppConfig = None, **options):
        if self._initialized:
            return
        if app_config is None:
            raise ValueError('app_config is required on first initialization.')

        super().__init__(**options)
        self.log = logging.getLogger(__name__)
        self.app_config = app_config
        self.pulling_service = PullingService(app_config)
        self._stop_requested = False

        trigger = self.create_trigger(app_config.properties['scheduler']['cron'])
        self.add_job(
            self.task,
            trigger=trigger,
            id='pulling_task',
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        self.__class__._initialized = True

    def task(self):
        self.log.info('Starting scheduler. Checking for files to download.')
        self.pulling_service.execute()

    def create_trigger(self, cron: str) -> CronTrigger:
        if not isinstance(cron, str) or not cron.strip():
            raise ValueError(f'Cron expression incorrect: {cron!r}')

        cron = cron.strip()
        self.log.info(f'cron: {cron}')
        parts = cron.split()

        if len(parts) == 5:
            return CronTrigger.from_crontab(cron, timezone='UTC')
        if len(parts) == 6:
            second, minute, hour, day, month, day_of_week = parts
            return CronTrigger(
                second=second,
                minute=minute,
                hour=hour,
                day=day,
                month=month,
                day_of_week=day_of_week,
                timezone='UTC',
            )
        raise ValueError(f'Cron expression incorrect: {cron!r}')

    def _handle_stop(self, signum, frame):
        self._stop_requested = True

    def execute_main_thread(self):
        signal.signal(signal.SIGTERM, self._handle_stop)
        signal.signal(signal.SIGINT, self._handle_stop)

        if not self.running:
            self.start()
        try:
            while not self._stop_requested:
                time.sleep(2)
        finally:
            if self.running:
                self.shutdown()
