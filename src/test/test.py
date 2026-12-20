import os
import hashlib
import uuid
from datetime import datetime
import random

# Function to calculate SHA-256 checksum of a file
def sha256_file(filepath):
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

# Set your folder path here (absolute/global path)
folder_path = r"../../raw"

# List of files to process
files = ["test1", "test2.txt", "test3.xml", "test4.pdf"]

allowed_message_types = [
    "ACLogbook", "EquipmentLogbook", "EngineeringDocument", "OperationReport",
    "CMSData", "RPASRecording", "SoftwareUpdateReport",
    "SHMData", "ReferenceData", "RLMISConfiguration"
]

# Output SQL filename
output_sql_file = "insert_qa_message.sql"

with open(output_sql_file, "w") as sql_file:
    for i, filename in enumerate(files, start=1):
        filepath = os.path.join(folder_path, filename)

        if not os.path.isfile(filepath):
            print(f"Warning: File {filepath} not found, skipping.")
            continue

        checksum = sha256_file(filepath)
        file_uid = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()

        # Customize other values as needed
        file_download_path = os.path.abspath(filepath)
        message_type = random.choice(allowed_message_types)
        sender_id = f"sender{i}"
        message_id = f"msg{i}"
        classification = f"class{i}"
        ec_flag = "true" if i % 2 == 1 else "false"
        ec_code = f"ec{i}"
        ear_flag = "false" if i % 2 == 1 else "true"
        ear_code = f"ear{i}"
        itar_flag = "true" if i % 2 == 1 else "false"
        itar_code = f"itar{i}"
        file_description = f"desc{i}"
        dest_location = ''  # empty as requested
        dest_layer = ''  # empty as requested
        status = "PENDING_PULLING_TESTING"
        trade_id = f"trade{i}"
        span_id = f"span{i}"


        # Escape single quotes in strings (if any)
        def esc(s):
            return s.replace("'", "''")


        insert_stmt = f"""
INSERT INTO QA_MESSAGE (
    "file_uid", "file_checksum", "file_download_path", "message_type",
    "sender_id", "message_id", "timestamp", "classification",
    "ec_flag", "ec_code", "ear_flag", "ear_code",
    "itar_flag", "itar_code", "file_description",
    "dest_location", "dest_layer", "status",
    "trace_id", "span_id"
) VALUES (
    '{file_uid}', '{checksum}', '{esc(file_download_path)}', '{esc(message_type)}',
    '{esc(sender_id)}', '{esc(message_id)}', '{timestamp}', '{esc(classification)}',
    {ec_flag}, '{esc(ec_code)}', {ear_flag}, '{esc(ear_code)}',
    {itar_flag}, '{esc(itar_code)}', '{esc(file_description)}',
    '{esc(dest_location)}', '{esc(dest_layer)}', '{status}',
    '{esc(trade_id)}', '{esc(span_id)}'
);
"""
        sql_file.write(insert_stmt)
