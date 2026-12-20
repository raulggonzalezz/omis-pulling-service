import logging
from typing import List

from src.app.model.qa_file_pulling import QaFilePulling
from metadata.model.message_status import PENDING_PULLING, ERROR_PULLING

log = logging.getLogger(__name__)


class QaFilePullingRepository:

    def __init__(self, postgres_client, formats):
        self.__client = postgres_client
        pattern = "|".join(fmt.lstrip(".") for fmt in formats)

        self.query_no_spark_format = f"""
            SELECT * 
            FROM qa_file_pulling 
            WHERE "file_path" !~* '\\.({pattern})$' 
            AND (status = '{PENDING_PULLING}' OR status = '{ERROR_PULLING}');
        """

        self.query_sprak_format = f"""
            SELECT * 
            FROM qa_file_pulling 
            WHERE "file_path" ~* '\\.({pattern})$' 
                AND (status = '{PENDING_PULLING}' OR status = '{ERROR_PULLING}');
        """

    @property
    def client(self):
        return self.__client

    def get_pending_messages(self) -> List[QaFilePulling]:
        return self.execute_pending_query(self.query_sprak_format)

    def get_pending_messages_no_spark_format(self) -> List[QaFilePulling]:
        return self.execute_pending_query(self.query_no_spark_format)

    def change_status(self, uid, status):
        """
        Updates the status of a specific file in the 'qa_file_pulling' table.
        Transaction and retries are managed internally by the custom send method.
        """
        query = 'UPDATE qa_file_pulling SET status = %s WHERE "file_uid" = %s'
        
        self.__client.send(query=query, data=(status, uid))


    def change_layer_n_location(self, uid, layer, location):
        query = '''
        UPDATE qa_file_pulling
        SET "dest_location" = %s,
            "dest_layer" = %s
        WHERE "file_uid" = %s
        '''

        self.__client.send(query=query, data=(location, layer, uid))

    def execute_pending_query(self, query):
        result = []
        attempts_copy = 10
        while attempts_copy > 0:
            try:
                with self.client.connection.cursor() as cur:
                    cur.execute(query)
                    rows = cur.fetchall()
                    colnames = [desc[0] for desc in cur.description]

                self.client.connection.commit()

                for row in rows:
                    data = dict(zip(colnames, row))
                    result.append(QaFilePulling(
                        file_uid=data.get("file_uid"),
                        file_checksum=data.get("file_checksum"),
                        file_path=data.get("file_path"),
                        message_type=data.get("message_type"),
                        sender_id=data.get("sender_id"),
                        message_id=data.get("message_id"),
                        timestamp=data.get("timestamp"),
                        classification=data.get("classification"),
                        ec_flag=data.get("ec_flag"),
                        ec_code=data.get("ec_code"),
                        ear_flag=data.get("ear_flag"),
                        ear_code=data.get("ear_code"),
                        itar_flag=data.get("itar_flag"),
                        itar_code=data.get("itar_code"),
                        file_description=data.get("file_description"),
                        dest_location=data.get("dest_location"),
                        dest_layer=data.get("dest_layer"),
                        status=data.get("status"),
                        trade_id=data.get("trace_id"),
                        span_id=data.get("span_id"),
                        dataset_name=data.get("dataset_name"),
                    ))
                break
            except Exception as exception:
                try:
                    self.client.connection.rollback()
                except Exception:
                    pass

                self.__client.restart(attempts_copy, exception)
                attempts_copy -= 1  

        return result

