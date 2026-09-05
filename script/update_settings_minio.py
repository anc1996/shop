for path in ['shop/settings/dev_settings.py', 'shop/settings/product_setting.py']:
    with open(path, 'r', encoding='utf-8') as f:
        c = f.read()
    target = "MINIO_ENABLED = os.getenv('SHOP_USE_MINIO', '0')"
    replacement = "MINIO_ENABLED = os.getenv('SHOP_USE_MINIO', '1')"
    if target in c:
        c = c.replace(target, replacement)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(c)
        print(f"Updated {path}: MinIO is now default (1)")
    else:
        print(f"Target not found in {path}")
