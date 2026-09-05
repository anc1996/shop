import os
import sys
import importlib
import django

sys.path.insert(0, '/home/source/Django/shop')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings.dev_settings')
django.setup()

from django.apps import apps

print("=== 1. Checking all installed apps ===")
for app in apps.get_app_configs():
    if 'shop.apps' in app.name or app.name in ['agent', 'areas', 'carts', 'contents', 'goods', 'oauth', 'orders', 'payment', 'users', 'verifications', 'shop_admin']:
        print(f"App: {app.name} -> {app.label}")

print("\n=== 2. Testing imports of all modules in shop/apps ===")
apps_dir = '/home/source/Django/shop/shop/apps'
failed = []
checked = 0
for root, dirs, files in os.walk(apps_dir):
    for f in files:
        if f.endswith('.py') and not f.startswith('__pycache__'):
            rel_path = os.path.relpath(os.path.join(root, f), apps_dir)
            module_name = rel_path.replace(os.path.sep, '.').rstrip('.py')
            if module_name.endswith('.__init__'):
                module_name = module_name[:-9]
            checked += 1
            try:
                importlib.import_module(module_name)
            except Exception as e:
                failed.append((module_name, str(e)))
                print(f"FAILED import: {module_name}: {e}")

print(f"\nTotal modules checked: {checked}, Failed: {len(failed)}")
if not failed:
    print("ALL APP MODULES IMPORT CLEANLY UNDER PYTHON 3.13 + DJANGO 6!")
