import hashlib
import logging
from pathlib import Path

from metadata.model.dataset import Dataset
from metadata.model.trace import Trace
from metadata.model.data_job import DataJob
from metadata.model.message_status import PULLING, ERROR_PULLING, RECEIVED
from metadata.tracker import track

from src.app.config.app_config import AppConfig
from src.app.service.abstract_service import AbstractService

class SparkFormatsService(AbstractService):

    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        # Implement the Singleton pattern
        if not cls._instance:
            cls._instance = super(SparkFormatsService, cls).__new__(cls)
        return cls._instance

    def __init__(self, app_config: AppConfig = None):
        # Evitar re-inicializar si la instancia ya existe (Patrón Singleton completo)
        self.log = logging.getLogger(__name__)
        if SparkFormatsService._initialized:
            return
        super().__init__(app_config.minio_client, app_config.folder_config)
        self.qa_file_pulling_repository = app_config.qa_file_pulling_repository
        self.download_path = app_config.download_path
        SparkFormatsService._initialized = True

    def execute(self):
        pending_files = self.qa_file_pulling_repository.get_pending_messages()
        # Read table
        for file_path, file, dataset, message_id, file_uid, message_type, trace in self.read_files(pending_files):
            try:
                path = self.get_full_path(message_type, message_id, file_uid, file_path)
                path_datahub = str(Path(path).parent)
                trace.next_node.append(Dataset(platform='lakehouse', entity=path_datahub))
                self.save(file_path, file, message_type, message_id, file_uid, trace)

                self.qa_file_pulling_repository.change_status(file_uid, RECEIVED)
            except Exception as e:
                self.log.error(f"Error al procesar/guardar el archivo {file_uid}: {e}")
                self.qa_file_pulling_repository.change_status(file_uid, ERROR_PULLING)

    def read_files(self, pending_files):
        for pending_file in pending_files:
            try:
                self.log.info(f"Try download...")
                self.log.info(f"pending_file.file_path: {pending_file.file_path}")
                trade_id = pending_file.trade_id
                span_id = pending_file.span_id
                metadata = pending_file.get_metadata()
                metadata['message_id'] = metadata.get('message_id')
                metadata['file_path'] = metadata.get('file_path')
                metadata['message_file_uid'] = metadata.get('file_uid')

                trace = Trace(
                    data_job=DataJob(task="omis-pulling-service"),
                    metadata = metadata,
                    run_id=trade_id,
                    trace_id=trade_id,
                    span_id=span_id)
                path_datahub = str(Path(pending_file.file_path).parent)
                trace.last_node.append(Dataset(platform='PostgreSQL', entity='qa_file_pulling'))
                trace.last_node.append(Dataset(platform='lakehouse', entity=path_datahub))
                text = self.read_file(pending_file, trace=trace)
                self.log.info('Finish read file')

                yield f'{self.download_path}{pending_file.get_file_name()}', text, pending_file.dataset_name, pending_file.message_id, pending_file.file_uid, pending_file.message_type, trace
            except Exception as e:
                self.log.error(e)
                if 'file reject' not in str(e):
                    self.qa_file_pulling_repository.change_status(pending_file.file_uid, ERROR_PULLING)
                continue

    @track(message='Reading file')
    def read_file(self, pending_file, trace):
        try:
            self.qa_file_pulling_repository.change_status(pending_file.file_uid, PULLING)
            new_path = f'{self.download_path}{pending_file.get_file_name()}'
            path_download = pending_file.file_path.replace(f's3://{self.minio_client.bucket}/', '')
            self.log.info(f"path_download: {path_download}")
            self.minio_client.download_file(path_download, new_path)

            h = hashlib.new("sha256")
            with open(new_path, "rb") as f:
                while chunk := f.read(8192):
                    h.update(chunk)

            text = ''
            with open(new_path, "r", encoding="utf-8") as f:
                text = f.read()

            trace.status = PULLING
            return text

        except Exception as e:
            trace.message = f'Error pulling file {pending_file.get_file_name()} in read operation: {e}'
            trace.status = ERROR_PULLING
            self.log.error(f'read_file: {e}', exc_info=True)
            self.qa_file_pulling_repository.change_status(pending_file.file_uid, ERROR_PULLING)
            raise e
