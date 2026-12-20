"""Application configuration and TraceCore lifecycle manager."""

import logging
from logging.config import dictConfig
from pathlib import Path
from typing import Any

import yaml

from src.app.clients.minio_client import MinioClient

from trace_core.clients.file_pulling_manager import FilePullingManager
from trace_core.config.config import config as trace_core_config
from trace_core.core.trace_core import TraceCore


class AppConfig:
    """Application configuration and TraceCore lifecycle manager."""

    _instance: "AppConfig | None" = None
    _initialized = False
    _trace_core_initialized = False

    def __new__(cls, *args: Any, **kwargs: Any) -> "AppConfig":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        """Create the singleton shell; initialize resources through initialize()."""

    @classmethod
    def initialize(
        cls,
        environment: str,
        config_source: str,
        config_app_path: str,
        resources_path: str | Path | None = None,
    ) -> "AppConfig":
        """Initialize TraceCore and the application clients."""
        if cls._initialized:
            return cls._instance

        if trace_core_config.is_initialized:
            raise RuntimeError(
                "TraceCore configuration is already initialized. "
                "AppConfig must own the application configuration lifecycle."
            )

        instance = cls()
        instance._resources_path = (
            Path(resources_path).resolve() if resources_path is not None else None
        )
        minio_client = None
        trace_core_started = False

        try:
            trace_core_config.initialize(
                config_source=config_source,
                config_app_path=config_app_path,
                environment=environment,
            )

            dictConfig(trace_core_config.logging)
            TraceCore.initialize(trace_core_config)
            trace_core_started = True
            cls._trace_core_initialized = True

            instance._properties = dict(trace_core_config.config)
            instance._folder_config = instance._load_folder_config()
            instance._download_path = instance._properties["files_path"]["download"]
            instance._processed_path = instance._properties["files_path"]["processed"]

            instance.minio_client = MinioClient(instance._properties["minio"])
            minio_client = instance.minio_client
            instance.file_pulling_manager = FilePullingManager()

            cls._initialized = True

            logging.getLogger(__name__).info(
                "Application configuration and TraceCore initialized."
            )
            return instance

        except Exception:
            if minio_client is not None:
                try:
                    minio_client.close()
                except Exception:
                    logging.getLogger(__name__).exception(
                        "Error closing MinIO after initialization failure."
                    )

            if trace_core_started:
                try:
                    TraceCore.shutdown()
                except Exception:
                    logging.getLogger(__name__).exception(
                        "Error shutting down TraceCore after initialization failure."
                    )

            cls._trace_core_initialized = False
            cls._initialized = False
            cls._instance = None
            raise

    @classmethod
    def get_instance(cls) -> "AppConfig":
        """Return the initialized singleton."""
        if not cls._initialized or cls._instance is None:
            raise RuntimeError(
                "AppConfig has not been initialized. "
                "Call AppConfig.initialize() before accessing it."
            )
        return cls._instance

    @staticmethod
    def _load_folder_config() -> dict[str, Any]:
        """Load the application file-path mapping YAML from the configured source."""
        resource_path = trace_core_config.config["minio"]["folder_config"]
        yaml_content = trace_core_config.read_resource(resource_path)
        return yaml.safe_load(yaml_content)

    @classmethod
    def shutdown(cls) -> None:
        """Release application clients, stop TraceCore, and reset the singleton."""
        instance = cls._instance
        shutdown_error = None

        if instance is not None:
            minio_client = getattr(instance, "minio_client", None)
            if minio_client is not None:
                try:
                    minio_client.close()
                except Exception as exc:
                    shutdown_error = exc

        try:
            if cls._trace_core_initialized:
                TraceCore.shutdown()
        except Exception as exc:
            if shutdown_error is None:
                shutdown_error = exc
            else:
                logging.getLogger(__name__).exception(
                    "Error shutting down TraceCore after a client shutdown failure."
                )
        finally:
            cls._trace_core_initialized = False
            cls._initialized = False
            cls._instance = None

        if shutdown_error is not None:
            raise shutdown_error

    @property
    def folder_config(self) -> dict[str, Any]:
        """Return the file-path mapping configuration."""
        return self._folder_config

    @property
    def properties(self) -> dict[str, Any]:
        """Return the application properties."""
        return self._properties

    @property
    def download_path(self) -> str:
        """Return the configured download path."""
        return self._download_path

    @property
    def processed_path(self) -> str:
        """Return the configured processed path."""
        return self._processed_path


def get_app_config() -> AppConfig:
    """Return the initialized application configuration."""
    return AppConfig.get_instance()
