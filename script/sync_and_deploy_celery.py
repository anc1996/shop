import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import sftp_upload, run_remote

files = [
    'shop/settings/dev_settings.py',
    'shop/settings/product_setting.py',
    'shop/apps/verifications/libs/SMScode/ccp_sms.py',
    'shop/apps/verifications/libs/ronglian_sms_sdk/SendMessage.py',
    'celery_tasks/send_sms_code/ronglian_sms_sdk/SendMessage.py',
    'deploy/systemd/shop-celery-worker.service',
    'deploy/systemd/shop-celery-beat.service',
    'deploy/systemd/shop-celery.env.example',
    'script/verify_all.py'
]

remote_base = '/home/source/Django/shop'

for f in files:
    local_p = os.path.normpath(f)
    remote_p = f"{remote_base}/{f.replace(os.sep, '/')}"
    sftp_upload(local_p, remote_p)

# Update systemd services on remote
deploy_cmds = """
cp /home/source/Django/shop/deploy/systemd/shop-celery-worker.service /etc/systemd/system/shop-celery-worker.service
cp /home/source/Django/shop/deploy/systemd/shop-celery-beat.service /etc/systemd/system/shop-celery-beat.service

cat << 'EOF' > /etc/shop/shop-celery.env
DJANGO_SETTINGS_MODULE=shop.settings.product_setting
SHOP_REDIS_HOST=127.0.0.1
SHOP_REDIS_PORT=6379
SHOP_REDIS_PASSWORD=123456
SHOP_CELERY_BROKER_URL=redis://:123456@127.0.0.1:6379/2
SHOP_CELERY_RESULT_BACKEND=redis://:123456@127.0.0.1:6379/10
SHOP_USE_MINIO=1
MINIO_ENDPOINT=http://192.168.20.2:9000
MINIO_BUCKET=shop-media
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=12345678
AWS_QUERYSTRING_AUTH=0
EOF
chmod 600 /etc/shop/shop-celery.env

systemctl daemon-reload
systemctl restart shop-celery-worker shop-celery-beat
sleep 2
systemctl is-active shop-celery-worker shop-celery-beat
ps aux | grep celery | grep -v grep
"""
run_remote(deploy_cmds)
