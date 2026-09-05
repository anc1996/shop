import os
import sys
import django
from django.db import connection

sys.path.insert(0, '/home/source/Django/shop')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings.dev_settings')
django.setup()

with connection.cursor() as cursor:
    cursor.execute("SHOW TABLES")
    tables = [row[0] for row in cursor.fetchall()]
    
    found_matches = []
    for table in tables:
        cursor.execute("SHOW COLUMNS FROM `{}`".format(table))
        columns = [c[0] for c in cursor.fetchall() if any(t in c[1].lower() for t in ['char', 'text', 'varchar'])]
        for col in columns:
            try:
                cursor.execute("SELECT count(*) FROM `{}` WHERE `{}` LIKE '%8888%'".format(table, col))
                cnt = cursor.fetchone()[0]
                if cnt > 0:
                    found_matches.append((table, col, cnt))
            except Exception as e:
                pass
print("Tables with :8888 in text columns:", found_matches)
