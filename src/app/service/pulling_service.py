import logging

from src.app.config.app_config import AppConfig
# from src.app.service.non_spark_formats_service import NonSparkFormatsService
from src.app.service.spark_formats_service import SparkFormatsService

log = logging.getLogger(__name__)


class PullingService:

    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        # Implement the Singleton pattern
        if not cls._instance:
            cls._instance = super(PullingService, cls).__new__(cls)
        return cls._instance

    def __init__(self, app_config: AppConfig = None):
        self.spark_formats_service = SparkFormatsService(app_config)
        
    def execute(self):
        self.spark_formats_service.execute()
        
