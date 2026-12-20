import logging
import os

import yaml
from metadata.collectors.postgres_client import PostgresClient
from metadata.config.config import Config
from metadata.config.minio_client import MinioClient

from src.app.repository.postgres_repository import QaFilePullingRepository


def replace_secrets(yaml_file: str) -> str:
    """
    Replace secrets in the YAML file content with environment variable values.

    :param yaml_file: Content of the YAML file as a string
    :return: YAML content with secrets replaced
    """
    if '${' in yaml_file:
        # Extract variable names between ${...}
        secrets = map(lambda v: v.split('}')[0], filter(lambda w: '}' in w, yaml_file.split('${')))
        for secret in secrets:
            # Replace each secret with its corresponding environment variable
            yaml_file = yaml_file.replace(f'${{{secret}}}', os.environ[secret])
    return yaml_file


def load_config(path: str) -> dict:
    """
    Load a YAML configuration file from disk, replacing any secrets with env vars.

    :param path: Path to the YAML file
    :return: Dictionary with loaded configuration
    """
    f = None
    try:
        f = open(path)
        yaml_file = replace_secrets(f.read())
        return yaml.safe_load(yaml_file)
    finally:
        if f is not None:
            f.close()


def load_args(args_list) -> dict:
    """
    Parse command-line arguments.

    :param args_list: List of arguments, typically sys.argv
    :return: Dictionary of key-value pairs (stripped of dashes)
    """
    args = {}
    for i in range(len(args_list)):
        if args_list[i].startswith("-"):
            args[args_list[i].replace('-', '')] = args_list[i + 1]
    return args


class AppConfig:
    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        # Implement the Singleton pattern
        if not cls._instance:
            cls._instance = super(AppConfig, cls).__new__(cls)
        return cls._instance

    def __init__(self, args_list=None):
        if not self._initialized:


            AppConfig._initialized = True
            config = Config()

            # # Load main configuration file
            self.__properties = config.properties
            #
            # # Configure logging_config
            # AppLogger(self.base_dir, self.__properties['logger']['path'], env=self.env).config_logger()
            log = logging.getLogger(__name__)
            self.__folder_config = config.load_config(self.__properties["minio"]["folder_config"])
            log.info('Load config paths...')


            # Initialize PostgreSQL client
            self.__postgres_client = PostgresClient(self.__properties['postgres'])
            self.__qa_file_pulling_repository = QaFilePullingRepository(self.__postgres_client, self.__properties['format'])
            log.info('PostgreSQL client loaded...')

            self.__download_path = self.__properties['files_path']['download']
            self.__processed_path = self.__properties['files_path']['processed']


            # Initialize Minion client
            self.__minion_client = MinioClient(self.properties['minio'])
            log.info('Minion client loaded...')

    @property
    def folder_config(self):
        """Returns the folder config."""
        return self.__folder_config

    @property
    def properties(self):
        """Returns the app properties."""
        return self.__properties

    @property
    def qa_file_pulling_repository(self):
        """Returns the initialized qa file pulling repository."""
        return self.__qa_file_pulling_repository

    @property
    def minio_client(self):
        """Returns the initialized minion client."""
        return self.__minion_client

    @property
    def download_path(self):
        """Returns the download path."""
        return self.__download_path

    @property
    def processed_path(self):
        """Returns the processed path."""
        return self.__processed_path

