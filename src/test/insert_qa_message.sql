
    INSERT INTO QA_MESSAGE (
        "file_uid", "file_checksum", "file_download_path", "message_type",
        "sender_id", "message_id", "timestamp", "classification",
        "ec_flag", "ec_code", "ear_flag", "ear_code",
        "itar_flag", "itar_code", "file_description",
        "dest_location", "dest_layer", "status",
        "trace_id", "span_id"
    ) VALUES (
        '8494f0ce_b6fc_46f5_b2de_dd31783ad4f4', 'd41e6f78aa591c226c9d6d810fc7a17d5b44c05d37cbc1f694e65f703ca41c14', 'raw\test1', 'SoftwareUpdateReport',
        'sender1', 'msg1', '2025_09_04T12:13:32.192303', 'class1',
        true, 'ec1', false, 'ear1',
        true, 'itar1', 'desc1',
        '', '', 'PENDING_PULLING_TESTING',
        'trade1', 'span1'
    );
    
    INSERT INTO QA_MESSAGE (
        "file_uid", "file_checksum", "file_download_path", "message_type",
        "sender_id", "message_id", "timestamp", "classification",
        "ec_flag", "ec_code", "ear_flag", "ear_code",
        "itar_flag", "itar_code", "file_description",
        "dest_location", "dest_layer", "status",
        "trace_id", "span_id"
    ) VALUES (
        '024247d5_eb8d_4b44_aae6_8f64a726fdbb', '329e29f98271cad42164f184ab94bff2e7ff00d882f5f3dc39f490b0550726ce', 'raw\test2.txt', 'EngineeringDocument',
        'sender2', 'msg2', '2025_09_04T12:13:32.196898', 'class2',
        false, 'ec2', true, 'ear2',
        false, 'itar2', 'desc2',
        '', '', 'PENDING_PULLING_TESTING',
        'trade2', 'span2'
    );
    
    INSERT INTO QA_MESSAGE (
        "file_uid", "file_checksum", "file_download_path", "message_type",
        "sender_id", "message_id", "timestamp", "classification",
        "ec_flag", "ec_code", "ear_flag", "ear_code",
        "itar_flag", "itar_code", "file_description",
        "dest_location", "dest_layer", "status",
        "trace_id", "span_id"
    ) VALUES (
        '3074b154_bf02_4cd0_acd3_43987b44776d', '6136950551f6839bac9de3964fcacd4b4f8ee9bb7d51a9da061c63c73ccb4e07', 'raw\test3.xml', 'SHMData',
        'sender3', 'msg3', '2025_09_04T12:13:32.200616', 'class3',
        true, 'ec3', false, 'ear3',
        true, 'itar3', 'desc3',
        '', '', 'PENDING_PULLING_TESTING',
        'trade3', 'span3'
    );
    
    INSERT INTO QA_MESSAGE (
        "file_uid", "file_checksum", "file_download_path", "message_type",
        "sender_id", "message_id", "timestamp", "classification",
        "ec_flag", "ec_code", "ear_flag", "ear_code",
        "itar_flag", "itar_code", "file_description",
        "dest_location", "dest_layer", "status",
        "trace_id", "span_id"
    ) VALUES (
        'a11de79c_770e_4821_a3da_9c7d9fa88c56', 'e8ebdaf00b9c6b74dd28fe334f3c3742a1df20c2ba621b1bbc72c02220755847', 'raw\test4.pdf', 'CMSData',
        'sender4', 'msg4', '2025_09_04T12:13:32.205790', 'class4',
        false, 'ec4', true, 'ear4',
        false, 'itar4', 'desc4',
        '', '', 'PENDING_PULLING_TESTING',
        'trade4', 'span4'
    );
    