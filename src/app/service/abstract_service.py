"""Abstract service providing common MinIO storage operations."""

import io
import logging
import os
from datetime import datetime
from typing import Any

log = logging.getLogger(__name__)


def remove_file(path: str) -> None:
    """Remove a local file.

    Args:
        path: Path to the local file to remove.

    Logs an error if the file cannot be removed.
    """
    try:
        os.remove(path)
        log.debug("Removed file: %s", path)
    except Exception:
        log.exception("Could not remove file: %s", path)


def read_file(file: str) -> str | None:
    """Read a local text file using UTF-8 encoding.

    Args:
        file: Path to the local file.

    Returns:
        The file content, or None if the file cannot be read.
    """
    try:
        with open(file, "r", encoding="utf-8") as file_handler:
            return file_handler.read()
    except Exception:
        log.exception("Could not read file: %s", file)
        return None


class AbstractService:
    """Provide common functionality for services storing files in MinIO.

    This class handles destination path generation and file storage.
    Functional status management and distributed tracing are delegated
    to the concrete service implementations.
    """

    def __init__(
        self,
        minio_client: Any,
        folder_config: dict[str, Any],
    ) -> None:
        """Initialize the service dependencies.

        Args:
            minio_client: MinIO client wrapper used for object storage.
            folder_config: Configuration mapping message types to
                destination folder and filename patterns.
        """
        self.minio_client = minio_client
        self.folder_config = folder_config
        self.log = logging.getLogger(
            f"{self.__class__.__module__}.{self.__class__.__name__}"
        )

    def save(
        self,
        file_download_path: str,
        file: str,
        message_type: str,
        message_id: str,
        file_uid: str,
    ) -> None:
        """Save file content to MinIO and remove the local source file.

        Args:
            file_download_path: Local path of the downloaded source file.
            file: File content to store.
            message_type: Message type used to resolve the destination.
            message_id: Message identifier.
            file_uid: File identifier used as the sender identifier
                in the destination filename.

        Raises:
            Exception: Propagates any error raised during MinIO storage.
        """
        self.log.info("Saving file: %s", file_download_path)

        path = self.get_full_path(
            message_type,
            message_id,
            file_uid,
            file_download_path,
        )

        try:
            self.minio_client.client.put_object(
                bucket_name=self.minio_client.bucket,
                object_name=path,
                data=io.BytesIO(file.encode("utf-8")),
                length=len(file),
            )
            self.log.info("Saved file in %s", path)

        except Exception:
            self.log.exception("Error saving file to MinIO: %s", path)
            raise

        finally:
            remove_file(file_download_path)

    def get_full_path(
        self,
        message_type: str,
        msg_id: str,
        sender_id: str,
        file_download_path: str,
    ) -> str:
        """Generate the destination object path using folder configuration.

        The destination folder is formatted with the current date, while
        the filename is generated using the message and sender identifiers.

        Args:
            message_type: Message type used to retrieve folder configuration.
            msg_id: Message identifier.
            sender_id: Sender identifier.
            file_download_path: Local file path used to extract the extension.

        Returns:
            The generated MinIO object path.

        Raises:
            KeyError: If the message type is missing from the configuration.
            Exception: Propagates errors encountered during path generation.
        """
        try:
            extension = file_download_path.split(".")[-1]
            date = datetime.now().strftime("%Y-%m-%d")

            msg_config = self.folder_config.get(message_type)
            if not msg_config:
                raise KeyError(
                    f"Message type '{message_type}' is missing "
                    "from the folder configuration."
                )

            folder = msg_config["fileLocation"].format(date=date)
            file_pattern = msg_config["filename"]

            filename = (
                f"{file_pattern.format(message_id=msg_id, sender_id=sender_id)}."
                f"{extension}"
            )

            path = os.path.join(folder, filename)
            self.log.info("Generated destination path: %s", path)

            return path

        except Exception:
            self.log.exception("Error generating destination path")
            raise
