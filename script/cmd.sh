cd /home/source/Django/shop && /root/anaconda3/envs/shop313/bin/python -c "
import os, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'shop.settings.dev_settings'
os.environ['SHOP_USE_MINIO'] = '1'
django.setup()
from django.core.files.storage import default_storage
print('Current URL:', default_storage.url('group1/test.jpg'))
"
