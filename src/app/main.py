"""Application entry point."""

import argparse
import logging
import os
from pathlib import Path

from src.app.config.app_config import AppConfig
from src.app.service.scheduler_service import SchedulerService


log = logging.getLogger(__name__)


def parse_arguments() -> argparse.Namespace:
    """Parse application startup arguments."""
    parser = argparse.ArgumentParser(description="OMIS Pulling Service")

    parser.add_argument(
        "--environment",
        "--env",
        dest="environment",
        default=os.getenv("ENVIRONMENT", "getafe"),
    )
    parser.add_argument(
        "--config-source",
        dest="config_source",
        default=os.getenv("CONFIG_SOURCE", "bitbucket"),
        choices=("local", "minio", "bitbucket"),
    )
    parser.add_argument(
        "--config-app-path",
        dest="config_app_path",
        default=os.getenv("CONFIG_APP_PATH", "omis-pulling-service"),
    )

    return parser.parse_args()


def main() -> None:
    """Initialize and execute the pulling scheduler."""
    args = parse_arguments()
    resources_path = Path(__file__).resolve().parent / "resources"

    try:
        AppConfig.initialize(
            environment=args.environment,
            config_source=args.config_source,
            config_app_path=args.config_app_path,
            resources_path=resources_path,
        )

        app_config = AppConfig.get_instance()
        scheduler_service = SchedulerService(app_config=app_config)

        scheduler_service.execute_main_thread()

    finally:
        AppConfig.shutdown()


if __name__ == "__main__":
    main()
