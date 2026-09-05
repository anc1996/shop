import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = """
cd /home/source/Django/shop && /root/anaconda3/envs/shop313/bin/python -c "
import os, django, time
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings.product_setting')
django.setup()

from celery_tasks.static_details.tasks import generate_static_index, get_detail_html

print('1. Dispatching generate_static_index asynchronously to shop queue...')
async_res = generate_static_index.delay()
print('Task ID:', async_res.id)
try:
    result = async_res.get(timeout=15)
    print('generate_static_index task completed! Result:', result, '| Status:', async_res.status)
except Exception as e:
    print('Task error:', e)

print('2. Dispatching get_detail_html(1) asynchronously to shop queue...')
async_res2 = get_detail_html.delay(1)
print('Task ID:', async_res2.id)
try:
    result2 = async_res2.get(timeout=15)
    print('get_detail_html task completed! Result:', result2, '| Status:', async_res2.status)
except Exception as e:
    print('Task error:', e)
"
"""
run_remote(cmd)
