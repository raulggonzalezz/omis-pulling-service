import unittest
import os
import psycopg2
import time

from fastapi.testclient import TestClient
from src.test.gen_test_rows import gen_test_rows
from src.app.config.app_config_mau import config
from src.app.main import app

client = TestClient(app)
conn = psycopg2.connect(
    dbname="postgres",
    user="postgres",
    password="buWLN01mBE",
    host="132.220.149.163",
    port="5432",

)

class MiTest(unittest.TestCase):
    """
    Test suite for uploading file operation data.

    This class contains unit tests designed to validate the download operation
    of file data files to a server endpoint. The tests simulate file donwloads,
    and verify that the server responds with the expected status code of 200.
    These tests ensure that the backend service is capable of correctly processing
    the downloaded data files.

    :ivar client: Client object used to make HTTP requests to the server during the tests.
    :type client: Any
    :ivar config: Configuration object containing API endpoint details.
    :type config: Any
    """
    def test_upload_flight_data(self):
        '''
        Random files generated and process completed successfully
        '''

        os.environ["TESTING"] = "1"
        gen_test_rows()

        with open("insert_qa_message.sql", "r") as f:
            sql_insert_file = f.read()

        cur = conn.cursor()
        cur.execute(sql_insert_file)
        conn.commit()

        time.sleep(5)

        response = client.get(
            '/airbus' + config.api.endpoint,
            params={"job_id": '123'}
        )

        assert response.status_code == 200
        assert response.json()['message'] == "File processed successfully"
        assert response.json()['n_filenames_processed'] == 4

        cur.close()
        conn.close()