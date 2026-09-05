import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = r"""
cd /home/source/Django/shop && /root/anaconda3/envs/shop313/bin/python -c "
import django, os
from django.db import connection
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings.dev_settings')
django.setup()

with connection.cursor() as cursor:
    cursor.execute('SHOW TABLES')
    tables = [row[0] for row in cursor.fetchall()]
    
    found_matches = []
    for table in tables:
        cursor.execute(f'SHOW COLUMNS FROM `{table}`')
        columns = [c[0] for c in cursor.fetchall() if any(t in c[1].lower() for t in ['char', 'text', 'varchar'])]
        for col in columns:
            try:
                cursor.execute(f'SELECT count(*) FROM `{table}` WHERE `{col}` LIKE \"%8888%\"')
                cnt = cursor.fetchone()[0]
                if cnt > 0:
                    found_matches.append((table, col, cnt))
            except Exception as e:
                pass
print('Tables with :8888 in text columns:', found_matches)
"
"""
run_remote(cmd)
