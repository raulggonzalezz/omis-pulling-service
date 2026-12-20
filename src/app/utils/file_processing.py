import logging
import zipfile, tarfile, os

from src.app.model.qa_file_pulling import QaFilePulling

log = logging.getLogger(__name__)


class FileProcessing:
    def __init__(self, qa_file_pulling: QaFilePulling, download_path: str, processed_path: str):
        self.qa_file_pulling = qa_file_pulling
        self.download_path = download_path
        self.processed_path = processed_path

    def process(self):
        match self.qa_file_pulling.get_file_format():
            case 'zip' | 'tar' | 'gz':
                return self.decompress_file()

            case _:
                log.warning(f'File format not supported. Format {self.qa_file_pulling.get_file_format()}')

    def decompress_file(self):
        download_complete_path = f'{self.download_path}{self.qa_file_pulling.get_file_name()}'
        if download_complete_path.endswith(".zip"):
            with zipfile.ZipFile(download_complete_path, "r") as z:
                z.extractall(self.processed_path)
                return list(map(lambda f: f'{self.processed_path}{f}', z.namelist()))
        elif download_complete_path.endswith((".tar.gz", ".tgz", ".tar")):
            with tarfile.open(download_complete_path, "r:*") as t:
                t.extractall(self.processed_path)
                return list(map(lambda f: f'{self.processed_path}{f}', t.getnames()))
        else:
            raise ValueError(f'File format not supported. Format {self.qa_file_pulling.get_file_format()}')

