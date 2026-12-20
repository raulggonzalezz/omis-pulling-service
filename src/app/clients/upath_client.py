import logging
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from upath import UPath

log = logging.getLogger(__name__)


class UPathClient:
    """Client for interacting with object storage through UPath."""

    def __init__(self, properties: Mapping[str, Any]):
        """Initialize the UPath client using application configuration."""
        self.bucket = properties["bucket"]
        self.message_folder = properties["message_folder"]
        self.url = properties.get("url")

        endpoint = self.url or f"{properties['host']}:{properties['port']}"
        secure = properties.get("secure", False)

        self.path = UPath(
            f"s3://{self.bucket}",
            key=properties["user"],
            secret=properties["password"],
            client_kwargs={"endpoint_url": f"http{'s' if secure else ''}://{endpoint}"},
        )

    async def save_file(
        self,
        file,
        metadata: Mapping[str, Any],
        bucket_name=None,
        trace=None,
    ):
        """Save a file using UPath."""
        object_name = self.get_full_path(metadata, file)
        target_path = self.path / object_name
        content = await file.read()

        try:
            target_path.write_bytes(content)
            log.info(
                "File %s saved to %s",
                file.filename,
                target_path.as_uri(),
            )
            return object_name, "file_uploaded"
        except Exception:
            log.exception(
                "Error saving file %s to %s",
                file.filename,
                target_path,
            )
            raise

    def read_file(self, path):
        """Read an object from storage as UTF-8 text."""
        try:
            file_path = self.path / path
            data = file_path.read_bytes()
            return data.decode("utf-8")
        except Exception:
            log.exception("Error reading file %s", path)
            raise

    def get_full_path(self, metadata, file):
        """Build the object path using the message configuration."""
        if metadata["layer"] == "raw":
            message_type = metadata["message_type"]
            message_config = self.message_folder[message_type]
            date = datetime.now().strftime("%Y-%m-%d")

            folder = message_config["location"].format(
                layer=metadata["layer"],
                date=date,
            )
            file_name = message_config["file_name"].format(
                message_id=metadata.get("message_id"),
                sender_id=metadata["sender_id"],
            )
        else:
            folder = metadata["layer"]
            file_name = file.filename

        return f"{folder}/{file_name}"

    def get_dataset(self, metadata):
        """Return the dataset associated with the message type."""
        message_config = self.message_folder[metadata["message_type"]]
        return message_config.get("dataset")
