import sys

from src.app.config.app_config import AppConfig
from src.app.service.scheduler_service import SchedulerService

if __name__ == '__main__':
    app_config = AppConfig(sys.argv)
    scheduler_service = SchedulerService(app_config=app_config)
    scheduler_service.start()

    scheduler_service.execute_main_thread()

