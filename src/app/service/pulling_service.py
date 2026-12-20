"""Service responsible for orchestrating file-pulling operations."""

from typing import Any

from typing_extensions import Self

from src.app.config.app_config import AppConfig
from src.app.service.spark_formats_service import SparkFormatsService


class PullingService:
    """Orchestrate the execution of file-pulling services.

    This class uses the Singleton pattern to ensure a single shared
    instance of the pulling service.
    """

    _instance: "PullingService | None" = None
    _initialized = False

    def __new__(
        cls,
        *args: Any,
        **kwargs: Any,
    ) -> Self:
        """Return the singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)

        return cls._instance

    def __init__(self, app_config: AppConfig | None = None) -> None:
        """Initialize the pulling service.

        Args:
            app_config: Application configuration passed to the underlying
                Spark formats service. Uses its default configuration
                when omitted.
        """
        if self._initialized:
            return

        self.spark_formats_service = SparkFormatsService(app_config)
        self._initialized = True

    def execute(self) -> None:
        """Execute the file-pulling process."""
        self.spark_formats_service.execute()
