# -*- coding: utf-8 -*-
import re

files = [
    'shop/apps/verifications/libs/SMScode/ccp_sms.py',
    'shop/apps/verifications/libs/ronglian_sms_sdk/SendMessage.py',
    'celery_tasks/send_sms_code/ronglian_sms_sdk/SendMessage.py'
]

for p in files:
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
    new_content = re.sub(r"'''(\s*1\..*?\\CCPRestSDK\.py)", r"r'''\1", content)
    if new_content != content:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Fixed raw docstring in {p}")
    else:
        print(f"Pattern not matched in {p}")
