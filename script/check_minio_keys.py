# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from script.remote_runner import run_remote

cmd = """
/root/anaconda3/envs/shop313/bin/python - << 'EOF'
import boto3
s3 = boto3.client('s3', endpoint_url='http://127.0.0.1:9000', aws_access_key_id='admin', aws_secret_access_key='12345678')
res = s3.list_objects_v2(Bucket='shop-media', MaxKeys=10)
for obj in res.get('Contents', []):
    print(obj['Key'])
EOF
"""
run_remote(cmd)
