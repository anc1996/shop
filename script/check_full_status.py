# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from script.remote_runner import run_remote

cmd = """
echo "=== 1. Systemctl Services Status ==="
for s in mysql redis nginx minio shop shop-celery-worker shop-celery-beat; do
    printf "%-20s : %s\\n" "$s" "$(systemctl is-active $s 2>/dev/null)"
done

echo -e "\\n=== 2. Listening Ports ==="
netstat -tulnp | grep -E ':(8049|9081|9000|9001|3306|6379|9200|80) '

echo -e "\\n=== 3. Python Processes (runserver / uwsgi / celery) ==="
ps aux | grep -E '(runserver|uwsgi|celery)' | grep -v grep | awk '{print $1, $2, $11, $12, $13, $14}'

echo -e "\\n=== 4. Docker Containers ==="
docker ps --format 'table {{.Names}}\\t{{.Status}}\\t{{.Ports}}'
"""

run_remote(cmd)
