import io
import logging
import os
from datetime import datetime

from metadata.model.trace import Trace
from metadata.model.message_status import PENDING_PULLING, PULLING, ERROR_PULLING, PENDING_DECODING, RECEIVED
from metadata.tracker import track

log = logging.getLogger(__name__)

def remove_file(path):
    try:
        os.remove(path)
        log.debug(f"remove: {path}")
    except Exception as e:
        log.debug("Not found file. {}. {}".format(path, e), exc_info=True)



def read_file(file):
    try:
        with open(file, 'r') as f:
            content = f.read()
        return content
    except Exception as e:
        log.error(e, exc_info=True)


class AbstractService:

    def __init__(self, minio_client, folder_config):
        self.minio_client = minio_client
        self.folder_config = folder_config
        self.log = logging.getLogger(self.__class__.__module__ + "." + self.__class__.__name__)

    @track(message='Save file in minio')
    def save(self, file_download_path, file, message_type, message_id, file_uid, trace: Trace):
        self.log.info(f'Saving file... {file_download_path}')
        path = self.get_full_path(message_type, message_id, file_uid, file_download_path)
        trace.add_metadata('dest_location', path)
        trace.metadata['dest_layer'] = 'raw'
        try:
            self.minio_client.client.put_object(
                bucket_name=self.minio_client.bucket,
                object_name=path,
                data=io.BytesIO(file.encode("utf-8")),
                length=len(file)
            )
            self.log.info(f'Saved file in {path}')
            trace.message = f"Saved pulled file in MinIO {file_download_path} dest_layer {trace.metadata['dest_layer']} path {path}"
            trace.status = RECEIVED
        except Exception as e:
            self.log.error(f"save: {e}", exc_info=True)
            trace.message = f"Error saving pulled file in MinIO {file_download_path} dest_layer {trace.metadata['dest_layer']} path {path}: {e}"
            trace.status = ERROR_PULLING
            raise e
        # finally: TODO to let reuse the same file
        #    remove_file(file_download_path)

    def get_full_path(self, message_type, msg_id, sender_id, file_download_path):
        """
        Generate the full path for storing a file in MinIO, based on metadata and the current date.
        :param message_type:
        :param msg_id:
        :param sender_id:
        :param file_download_path:
        :return: String representing the full object path in MinIO.
        """
        try:
            extension = file_download_path.split('.')[-1]
            date = datetime.now().strftime('%Y-%m-%d')
            
            # 1. Fetch the target message configuration block from your new structured YAML
            msg_config = self.folder_config.get(message_type)
            if not msg_config:
                raise KeyError(f"Message type '{message_type}' is missing from the folder configuration.")
            
            # 2. Extract and format the folder path string
            folder = msg_config['fileLocation'].format(date=date)
            
            # 3. Extract and format the file string using your updated snake_case parameters
            file_pattern = msg_config['filename']
            file = f"{file_pattern.format(message_id=msg_id, sender_id=sender_id)}.{extension}"
            
            # 4. Join components safely into a unified absolute destination path string
            path = os.path.join(folder, file)
            self.log.info(f'get_full_path: {path}')
            return path
            
        except Exception as e:
            self.log.error(f'get_full_path error processing paths: {e}', exc_info=True)
            raise e

