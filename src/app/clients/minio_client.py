# Logging module for capturing logs
import io
import logging
import os
from datetime import datetime
from typing import Any

# MinIO Python SDK
from minio import Minio, S3Error
from urllib3 import PoolManager, Timeout

# Create logger for this module
log = logging.getLogger(__name__)


class MinioClient:
    """
    Client for interacting with a MinIO object storage service.
    """

    def __init__(
        self,
        properties: dict[str, Any] | None = None,
        env: str | None = None,
    ):
        """
        Initialize the MinIO client with the given configuration.

        :param properties: Dictionary containing host, port, credentials, etc.
        """
        self.http_client = None
        self.client = None

        if properties is not None and env != "-local":
            self.http_client = PoolManager(
                timeout=Timeout(
                    total=15
                    if properties.get("timeout") is None
                    else properties["timeout"]
                )
            )

            try:
                self.bucket = properties["bucket"]
                self.message_folder = properties.get("message_folder")
                url = (
                    properties.get("url")
                    if properties.get("url") is not None
                    else "{}:{}".format(
                        properties["host"],
                        properties["port"],
                    )
                )

                secure = os.getenv("MINIO_SECURE", "False") != "False"
                if secure:
                    os.environ["SSL_CERT_FILE"] = os.getenv("MINIO_CERT")

                self.client = Minio(
                    endpoint=url,
                    access_key=properties["user"],
                    secret_key=properties["password"],
                    secure=secure,
                    http_client=self.http_client,
                )
                self.create_bucket(self.bucket)

            except Exception:
                self.close()
                raise

        elif env != "-local":
            self.path = (
                os.getenv("MINIO_PATH_CONFIG")
                if os.getenv("MINIO_PATH_CONFIG")
                else os.getenv("PATH_CONFIG")
            )
            self.bucket = os.getenv("MINIO_BUCKET_CONFIG")
            secure = os.getenv("MINIO_SECURE", "False") != "False"
            if secure:
                os.environ["SSL_CERT_FILE"] = os.getenv("MINIO_CERT")

            url = (
                os.getenv("MINIO_URL")
                if os.getenv("MINIO_URL") is not None
                else "{}:{}".format(
                    os.getenv("MINIO_HOST"),
                    os.getenv("MINIO_PORT"),
                )
            )

            self.client = Minio(
                endpoint=url,
                access_key=os.getenv("MINIO_ACCESS_KEY"),
                secret_key=os.getenv("MINIO_SECRET_KEY"),
                secure=secure,
            )

    async def save_file(
        self,
        file,
        metadata,
        bucket_name=None,
    ):
        """
        Save an uploaded file to a MinIO bucket, using a folder prefix with the current date.
        """

        # Create the full object path
        object_name = self.get_full_path(metadata, file)

        if bucket_name is None:
            bucket_name = self.bucket

        # Read file content into memory
        content = await file.read()
        stream = io.BytesIO(content)

        # Save the file to MinIO
        self.save_file_minio(
            bucket_name,
            object_name,
            stream,
            content,
            file,
        )

        log.info(
            "File %s saved to Minio bucket %s",
            file.filename,
            bucket_name,
        )

        return object_name, "file_uploaded"

    def save_file_minio(
        self,
        bucket_name,
        object_name,
        stream,
        content,
        file,
    ):
        """
        Save an uploaded file to a MinIO bucket.
        """

        try:
            self.client.put_object(
                bucket_name,
                object_name,
                stream,
                length=len(content),
                content_type=file.content_type,
            )
        except Exception as error:
            log.error(
                "Error saving file %s to Minio: %s",
                file.filename,
                error,
            )
            raise

    def create_bucket(self, bucket_name):
        """
        Create a new bucket in MinIO if it does not already exist.

        :param bucket_name: Name of the bucket to ensure
        """
        if not self.client.bucket_exists(bucket_name):
            self.client.make_bucket(bucket_name)

    def get_full_path(self, metadata, file):
        """
        Generate the full path for storing a file in MinIO, based on metadata and the current date.

        :param metadata: Dictionary containing 'message_type', 'message_id', and 'sender_id'.
        :return: String representing the full object path in MinIO.
        """
        if metadata["layer"] == "raw":
            message_id = metadata.get("message_id")
            date = datetime.now().strftime("%Y-%m-%d")

            folder = self.message_folder[metadata["message_type"]]["location"].format(
                layer=metadata["layer"],
                date=date,
            )

            file = self.message_folder[metadata["message_type"]]["file_name"].format(
                message_id=message_id,
                sender_id=metadata["sender_id"],
            )
        else:
            folder = metadata["layer"]
            file = file.filename

        return f"{folder}/{file}"

    def read_file(self, path, bucket_name=None):
        """
        Read a UTF-8 object from MinIO and release its HTTP response.
        """
        if bucket_name is None:
            bucket_name = self.bucket

        response = self.client.get_object(
            bucket_name=bucket_name,
            object_name=path,
        )

        try:
            file_bytes = response.read()
            return file_bytes.decode("utf-8")
        finally:
            response.close()
            response.release_conn()

    def file_list(self, carpeta: str, bucket_name: str | None = None):
        """
        Return a list of files inside a folder in a MinIO bucket.

        :param bucket_name: Bucket name
        :param carpeta: Folder prefix
        :return: List of object names
        """
        files = []

        if bucket_name is None:
            bucket_name = self.bucket

        try:
            objects = self.client.list_objects(
                bucket_name,
                prefix=carpeta,
                recursive=True,
            )

            for obj in objects:
                if not obj.object_name.endswith("/"):
                    files.append(obj.object_name)

        except S3Error as e:
            log.error(f"Error accessing MinIO: {e}")

        return files

    def move_files(self, bucket_name, source_path, sink_path):
        """
        Move a file inside MinIO: copy it and then delete the original.
        """
        from minio.commonconfig import CopySource

        self.client.copy_object(
            bucket_name=bucket_name,
            object_name=sink_path,
            source=CopySource(bucket_name, source_path),
        )

        self.client.remove_object(bucket_name, source_path)

        log.info(f"File {source_path} moved to {sink_path}")

        return True

    def download_file(self, file_download_path, download_path):
        """
        Download an object from MinIO to a local path.
        """
        self.client.fget_object(
            self.bucket,
            file_download_path,
            download_path,
        )

    def close(self):
        """
        Release the HTTP connection pool owned by this client.
        """
        if self.http_client is not None:
            self.http_client.clear()
            self.http_client = None
