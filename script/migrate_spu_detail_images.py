import os
import sys
import re
import requests
import django
from django.db import connection

sys.path.insert(0, '/home/source/Django/shop')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings.dev_settings')
django.setup()

from minio import Minio
from goods.models import SPU

client = Minio('192.168.20.2:9000', access_key='admin', secret_key='12345678', secure=False)
bucket = 'shop-media'

urls = set()
for spu in SPU.objects.all():
    for f in ['desc_detail', 'desc_pack', 'desc_service']:
        val = getattr(spu, f, '')
        if val:
            found = re.findall(r'http://192\.168\.20\.2:8888/(group1/[^\s\"\'<>]+)', val)
            for path in found:
                urls.add(path)

print(f"Found {len(urls)} distinct FastDFS images in SPU descs.")

uploaded_count = 0
for rel_path in sorted(urls):
    source_url = f"http://192.168.20.2:8888/{rel_path}"
    target_object = f"media/legacy/{rel_path}"
    
    # Check if already in MinIO
    try:
        stat = client.stat_object(bucket, target_object)
        print(f"Already in MinIO: {target_object} ({stat.size} bytes)")
    except Exception:
        # Download from FastDFS
        resp = requests.get(source_url, timeout=10)
        if resp.status_code == 200:
            import io
            data = resp.content
            client.put_object(
                bucket,
                target_object,
                io.BytesIO(data),
                length=len(data),
                content_type=resp.headers.get('Content-Type', 'image/jpeg')
            )
            print(f"Uploaded to MinIO: {target_object} ({len(data)} bytes)")
            uploaded_count += 1
        else:
            print(f"Failed to fetch from FastDFS: {source_url} (HTTP {resp.status_code})")

print(f"Upload complete. Uploaded: {uploaded_count}, Total: {len(urls)}")

# Now update SPU desc fields in database:
# Replace http://192.168.20.2:8888/group1/ with http://192.168.20.2:9000/shop-media/media/legacy/group1/
updated_spus = 0
for spu in SPU.objects.all():
    changed = False
    for f in ['desc_detail', 'desc_pack', 'desc_service']:
        val = getattr(spu, f, '')
        if val and '192.168.20.2:8888/group1/' in val:
            new_val = val.replace('http://192.168.20.2:8888/group1/', 'http://192.168.20.2:9000/shop-media/media/legacy/group1/')
            setattr(spu, f, new_val)
            changed = True
    if changed:
        spu.save()
        updated_spus += 1
        print(f"Updated SPU {spu.id}: {spu.name}")

print(f"Database updated. Updated SPUs: {updated_spus}")
