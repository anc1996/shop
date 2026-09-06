# -*- coding: utf-8 -*-
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, "shop", "apps"))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "shop.settings.dev_settings")
import django
django.setup()

from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings
from goods.models import SKUImage, Brand

print("1. Checking storage class and location:")
print("   Storage class:", type(default_storage))
print("   Location:", getattr(default_storage, "location", None))

print("\n2. Checking historical database records:")
first_img = SKUImage.objects.first()
print("   SKUImage DB value:", first_img.image.name)
print("   SKUImage URL:", first_img.image.url)
assert "media/legacy/group1" in first_img.image.url, f"Expected media/legacy/group1 in url, got {first_img.image.url}"
assert default_storage.exists(first_img.image.name), f"File {first_img.image.name} must exist in MinIO"

with default_storage.open(first_img.image.name, "rb") as f:
    sample_bytes = f.read(20)
    print("   Read historical bytes successfully:", len(sample_bytes), "bytes")

print("\n3. Testing new file save and full lifecycle:")
test_rel_path = "sku/phase1_unit_verify.txt"
saved_name = default_storage.save(test_rel_path, ContentFile(b"Phase 1 HybridMinIOStorage Verification OK"))
print("   Saved logical name:", saved_name)
assert saved_name == test_rel_path, f"Expected {test_rel_path}, got {saved_name}"

new_url = default_storage.url(saved_name)
print("   New file URL:", new_url)
assert "media/sku/phase1_unit_verify.txt" in new_url, f"Expected media/sku/... in url, got {new_url}"
assert "legacy" not in new_url, f"New file must NOT contain legacy in url! Got: {new_url}"

assert default_storage.exists(saved_name), "New file must exist in MinIO"

with default_storage.open(saved_name, "rb") as f:
    content = f.read()
    print("   Read new file content:", content.decode())
    assert content == b"Phase 1 HybridMinIOStorage Verification OK"

# Check underlying S3 key directly in bucket
norm_key = default_storage._normalize_name(saved_name)
print("   Normalized S3 Key in MinIO:", norm_key)
assert norm_key == "media/sku/phase1_unit_verify.txt"

# Clean up
default_storage.delete(saved_name)
assert not default_storage.exists(saved_name), "File should be deleted"
print("   Deleted new test file successfully.")

print("\n4. Testing relative URL mode:")
setattr(settings, "USE_RELATIVE_MEDIA_URL", True)
rel_hist = default_storage.url(first_img.image.name)
rel_new = default_storage.url("sku/test.jpg")
print("   Relative historical URL:", rel_hist)
print("   Relative new URL:", rel_new)
assert rel_hist.startswith("/media/legacy/group1/"), f"Wrong rel_hist: {rel_hist}"
assert rel_new == "/media/sku/test.jpg", f"Wrong rel_new: {rel_new}"

setattr(settings, "USE_RELATIVE_MEDIA_URL", False)
print("\n>>> ALL PHASE 1 STORAGE VERIFICATIONS PASSED 100%! <<<")
