import os
import hashlib
import string
import uuid
from datetime import datetime
import random
from reportlab.pdfgen import canvas

# Function to calculate SHA-256 checksum of a file
def sha256_file(filepath):
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def random_text(length=100):
    return ''.join(random.choices(string.ascii_letters + string.digits + "", k=length))

def create_files(folder_path, files):
    for fname in files:
        fpath = os.path.join(folder_path, fname)

        if fname.endswith(".txt") or fname.endswith(".logs"):
            with open(fpath, "w") as f:
                f.write(random_text(200))

        elif fname.endswith(".xml"):
            with open(fpath, "w") as f:
                f.write(f"<root>\n <message>{random_text(50)}</message>\n</root>")

        elif fname.endswith(".pdf"):
            c = canvas.Canvas(fpath)
            c.drawString(100, 750, random_text(40))
            c.drawString(100, 730, random_text(40))
            c.save()

        else:
            with open(fpath, "w") as f:
                f.write(random_text(100))

def gen_test_rows():

    # Set your folder path here (absolute/global path)
    folder_path = r"../app/raw"

    # List of files to process
    files = ["test1", "test2.txt", "test3.xml", "test4.pdf"]

    create_files(folder_path, files)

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
            clean_path = filepath[filepath.index("raw"):]

            if not os.path.isfile(filepath):
                print(f"Warning: File {filepath} not found, skipping.")
                continue

            checksum = sha256_file(filepath)
            file_uid = str(uuid.uuid4())
            timestamp = datetime.now().isoformat()

            # Customize other values as needed
            file_download_path = clean_path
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

if __name__ == "__main__":
    gen_test_rows()
