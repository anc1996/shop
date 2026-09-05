import os
import sys
import django

sys.path.insert(0, '/home/source/Django/shop')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings.dev_settings')
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()

admins = User.objects.filter(is_staff=True)
print(f"Total admin/staff users: {admins.count()}")
for u in admins:
    print(f"User: id={u.id}, username={u.username}, is_superuser={u.is_superuser}, is_active={u.is_active}")
