import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = r"""
echo "=== 1. Environment and Versions ==="
/root/anaconda3/envs/shop313/bin/python -c "import django, sys, celery; print('Python:', sys.version.split()[0], '| Django:', django.get_version(), '| Celery:', celery.__version__)"

echo "=== 2. Infrastructure Services Status ==="
systemctl is-active mysql redis nginx minio shop-celery-worker shop-celery-beat

echo "=== 3. 9081 Process (Python 3.13) ==="
ps aux | grep 9081 | grep -v grep

echo "=== 4. Unit Tests (agent + users) ==="
cd /home/source/Django/shop && SHOP_USE_MINIO=1 /root/anaconda3/envs/shop313/bin/python manage.py test agent users

echo "=== 5. MinIO URLs on Homepage (Port 9081) ==="
python3 -c "
import urllib.request
html = urllib.request.urlopen('http://127.0.0.1:9081/').read().decode('utf-8')
print('MinIO links:', html.count(':9000/shop-media'), '| FastDFS links:', html.count(':8888'), '| Expiring params:', html.count('X-Amz-Expires'))
"

echo "=== 6. Elasticsearch Search ==="
curl -s "http://127.0.0.1:9081/search/?q=Apple" | grep -o "Apple[^<]*" | head -n 3

echo "=== 7. Agent Tools & Chat ==="
curl -s http://127.0.0.1:9081/agent/tools/ | head -c 200
echo ""
curl -s -X POST http://127.0.0.1:9081/agent/chat/ -H "Content-Type: application/json" -d '{"query": "MacBook"}' | head -c 300
echo ""

echo "=== 8. Celery Worker Active Inspection ==="
cd /home/source/Django/shop && /root/anaconda3/envs/shop313/bin/python -m celery -A celery_tasks.main:celery_app inspect ping --destination=shop-worker@ziliao
"""
run_remote(cmd)
