# -*- coding: utf-8 -*-
import os

url_file = os.path.join("shop", "urls.py")
with open(url_file, "r", encoding="utf-8") as f:
    content = f.read()

old_url = 'url=f"{settings.MINIO_ENDPOINT}/{settings.MINIO_BUCKET}/media/%(path)s",'
new_url = "url=f\"{getattr(settings, 'MINIO_ENDPOINT', 'http://192.168.20.2:9000')}/{getattr(settings, 'MINIO_BUCKET', 'shop-media')}/media/%(path)s\","

if old_url in content:
    content = content.replace(old_url, new_url, 1)
    with open(url_file, "w", encoding="utf-8") as f:
        f.write(content)
    print("shop/urls.py safely updated with getattr!")
else:
    print("old_url pattern not found or already updated.")
