# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from script.remote_runner import sftp_upload, run_remote

files_to_sync = [
    ("shop/utils/upload_utils.py", "/home/source/Django/shop/shop/utils/upload_utils.py"),
    ("shop/apps/shop_admin/storage.py", "/home/source/Django/shop/shop/apps/shop_admin/storage.py"),
    ("shop/apps/goods/models.py", "/home/source/Django/shop/shop/apps/goods/models.py"),
    ("shop/apps/contents/models.py", "/home/source/Django/shop/shop/apps/contents/models.py"),
    ("shop/urls.py", "/home/source/Django/shop/shop/urls.py"),
    ("shop/apps/shop_admin/views/SpusViewSet.py", "/home/source/Django/shop/shop/apps/shop_admin/views/SpusViewSet.py"),
    ("shop/apps/shop_admin/serializers/brand_serializer.py", "/home/source/Django/shop/shop/apps/shop_admin/serializers/brand_serializer.py"),
    ("shop/apps/shop_admin/serializers/image_serializer.py", "/home/source/Django/shop/shop/apps/shop_admin/serializers/image_serializer.py"),
]

print("Syncing files to remote server...")
for local_path, remote_path in files_to_sync:
    sftp_upload(local_path, remote_path)
print("All files synced!")
