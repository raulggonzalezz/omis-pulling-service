from dataclasses import dataclass
from typing import Optional


@dataclass
class QaFilePulling:
    file_uid: str
    file_checksum: str
    file_path: str
    message_type: Optional[str]
    sender_id: Optional[str]
    message_id: Optional[str]
    timestamp: Optional[str]
    classification: Optional[str]
    ec_flag: Optional[bool]
    ec_code: Optional[str]
    ear_flag: Optional[bool]
    ear_code: Optional[str]
    itar_flag: Optional[bool]
    itar_code: Optional[str]
    file_description: Optional[str]
    dest_location: Optional[str]
    dest_layer: Optional[str]
    status: Optional[str]
    trade_id: Optional[str]
    span_id: Optional[str]
    dataset_name: Optional[str]

    def get_file_name(self):
        return self.file_path.split('/')[-1]

    def get_file_format(self):
        return self.get_file_name().split('.')[-1]

    def get_metadata(self):
        metadata = self.__dict__.copy()
        metadata['timestamp'] = metadata.get('timestamp').isoformat()
        del metadata['status']
        del metadata['trade_id']
        del metadata['span_id']

        # mapping from headers and xml mapping
        mapeo = {
            'ec_flag': 'ec_flag',
            'file_uid': 'file_uid',
            'file_checksum': 'file_checksum',
            'file_path': 'file_path',
            'file_path': 'path',
            'message_type': 'message_type',
            'sender_id': 'sender_id',
            'message_id': 'msg_id',
            'ec_code': 'ec_code',
            'ear_flag': 'ear_flag',
            'itar_code': 'itar_code',
            'file_description': 'file_description',
            'dest_layer': 'layer'
        }

        metadata = {mapeo.get(k, k): v for k, v in metadata.items()}

        return metadata
