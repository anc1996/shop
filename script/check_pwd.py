import os
import sys
import django

sys.path.insert(0, '/home/source/Django/shop')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings.dev_settings')
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()
u = User.objects.get(username='admin')
for pwd in ['123456', '12345678', 'admin', 'admin123', 'admin123456']:
    if u.check_password(pwd):
        print(f"Password for 'admin' is: '{pwd}'")
        break
else:
    print("Password not in common list")
