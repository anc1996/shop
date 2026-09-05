import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = """
pkill -f "runserver 0.0.0.0:9081" || true
sleep 1
cd /home/source/Django/shop
nohup env SHOP_USE_MINIO=1 DJANGO_SETTINGS_MODULE=shop.settings.dev_settings /root/anaconda3/envs/shop313/bin/python manage.py runserver 0.0.0.0:9081 --noreload > /home/source/Django/shop/logs/runserver-9081.log 2>&1 &
sleep 2
ps aux | grep 9081 | grep -v grep
curl -sI http://127.0.0.1:9081/ | head -n 5
"""
run_remote(cmd)
