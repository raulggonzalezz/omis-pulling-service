"""Service for downloading pending files from MinIO and saving them."""

import logging
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

from minio.error import S3Error
from trace_core.clients.file_pulling_manager import FilePullingStatus
from trace_core.core.trace import Trace
from typing_extensions import Self

from src.app.config.app_config import AppConfig, get_app_config
from src.app.service.abstract_service import AbstractService


class SparkFormatsService(AbstractService):
    """Download and process files registered in the file-pulling manager.

    The service uses a singleton instance and records the final processing
    status in the file-pulling manager and the ``qa_message`` Kafka topic.
    Files that are not yet available in MinIO are skipped without changing
    their current status.
    """

    _instance: "SparkFormatsService | None" = None
    _initialized = False

    def __new__(
        cls,
        *args: Any,
        **kwargs: Any,
    ) -> Self:
        """Return the single shared instance of this service."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, app_config: AppConfig | None = None) -> None:
        """Initialize the service once using the application configuration.

        Args:
            app_config: Application configuration. The global configuration
                is used when this argument is not provided.
        """
        if SparkFormatsService._initialized:
            return

        self.log = logging.getLogger(__name__)
        config_app = app_config or get_app_config()

        super().__init__(config_app.minio_client, config_app.folder_config)

        self.file_pulling_manager = config_app.file_pulling_manager
        self.download_path = config_app.download_path
        SparkFormatsService._initialized = True

    def execute(self) -> None:
        """Process pending files and record their final status."""
        pending_files = self.file_pulling_manager.get_pending_files()

        for (
            file_path,
            file_content,
            _dataset,
            message_id,
            file_uid,
            message_type,
        ) in self.read_files(pending_files):
            try:
                # save the file in its destination
                self.save(
                    file_path,
                    file_content,
                    message_type,
                    message_id,
                    file_uid,
                )

                # update the file pulling
                self.file_pulling_manager.update_status(
                    message_id,
                    file_uid,
                    FilePullingStatus.RECEIVED,
                )

                # trace the status to qa_message
                Trace.kafka(
                    topic="qa_message",
                    payload={
                        "message_id": message_id,
                        "file_uid": file_uid,
                        "message_type": message_type,
                        "file_path": file_path,
                        "status": FilePullingStatus.RECEIVED,
                        "status_message": f"File pulled {file_path}",
                    },
                ).send()

            except Exception:
                self.log.exception("Error pulling file %s", file_uid)

                # update the file pulling
                self.file_pulling_manager.update_status(
                    message_id,
                    file_uid,
                    FilePullingStatus.ERROR_PULLING,
                )

                # trace the status to qa_message
                Trace.kafka(
                    topic="qa_message",
                    payload={
                        "message_id": message_id,
                        "file_uid": file_uid,
                        "message_type": message_type,
                        "file_path": file_path,
                        "status": FilePullingStatus.ERROR_PULLING,
                        "status_message": f"Error pulling file {file_uid}",
                    },
                ).send()

    def read_files(
        self,
        pending_files: Sequence[dict[str, Any]],
    ) -> Iterator[tuple[str, str, Any, Any, Any, Any]]:
        """Download pending files and yield their content and metadata.

        Files that are not present in MinIO yet are skipped. Other download
        or file-reading errors are recorded as ``ERROR_PULLING``.

        Args:
            pending_files: File metadata records returned by the file-pulling
                manager.

        Yields:
            A tuple containing the local file path, file content, dataset
            name, message ID, file UID, and message type.
        """
        for pending_file in pending_files:
            file_path = pending_file["file_path"]
            message_id = pending_file["message_id"]
            file_uid = pending_file["file_uid"]
            message_type = pending_file["message_type"]

            try:
                self.log.info(
                    "Try download... pending_file.file_path: %s",
                    file_path,
                )

                file_content = self.read_file(pending_file)
                if file_content is None:
                    continue

                file_name = Path(file_path).name

                yield (
                    f"{self.download_path}{file_name}",
                    file_content,
                    pending_file.get("dataset_name"),
                    message_id,
                    file_uid,
                    message_type,
                )

            except Exception:
                self.log.exception("Error processing file %s", file_uid)

                # update the file pulling
                self.file_pulling_manager.update_status(
                    message_id,
                    file_uid,
                    FilePullingStatus.ERROR_PULLING,
                )

                # trace the status to qa_message
                Trace.kafka(
                    topic="qa_message",
                    payload={
                        "message_id": message_id,
                        "file_uid": file_uid,
                        "message_type": message_type,
                        "file_path": file_path,
                        "status": FilePullingStatus.ERROR_PULLING,
                        "status_message": f"Error pulling file {file_uid}",
                    },
                ).send()

    def read_file(self, pending_file: dict[str, Any]) -> str | None:
        """Download a file from MinIO and return its UTF-8 content.

        If MinIO reports that the object does not exist, return ``None`` so
        the caller can leave the pending record unchanged. Other S3 errors
        are propagated to the caller.

        Args:
            pending_file: Metadata record containing the file path and UID.

        Returns:
            The downloaded file content, or ``None`` if the object is absent.
        """
        file_uid = pending_file["file_uid"]
        file_path = pending_file["file_path"]
        file_name = Path(file_path).name
        local_path = f"{self.download_path}{file_name}"

        path_download = file_path.replace(
            f"s3://{self.minio_client.bucket}/",
            "",
        )

        self.log.info("path_download: %s", path_download)

        try:
            self.minio_client.download_file(path_download, local_path)
        except S3Error as error:
            if error.code == "NoSuchKey":
                self.log.info(
                    "File is not available in MinIO yet: %s",
                    file_uid,
                )
                return None
            raise

        with open(local_path, encoding="utf-8") as downloaded_file:
            return downloaded_file.read()
