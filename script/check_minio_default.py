import os, sys
sys.path.insert(0, '/home/source/Django/shop')
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "shop.settings.dev_settings")
import django
django.setup()
from django.conf import settings
print("MINIO_ENABLED:", settings.MINIO_ENABLED)
print("DEFAULT_FILE_STORAGE:", settings.DEFAULT_FILE_STORAGE)
print("STORAGES['default']:", settings.STORAGES['default'])
