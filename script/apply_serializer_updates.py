# -*- coding: utf-8 -*-
import os

# 1. Update SpusViewSet.py
spu_view_file = os.path.join("shop", "apps", "shop_admin", "views", "SpusViewSet.py")
with open(spu_view_file, "r", encoding="utf-8") as f:
    spu_code = f.read()

if "from django.db import transaction" not in spu_code:
    spu_code = "from django.db import transaction\nfrom django.conf import settings\nfrom celery_tasks.static_details.tasks import get_detail_html\n" + spu_code

old_image_return = """        return Response({
            'img_url': default_storage.url(image_url)
        },status=HTTP_201_CREATED)"""

new_image_return = """        if getattr(settings, 'USE_RELATIVE_MEDIA_URL', False):
            clean_key = image_url.lstrip('/')
            relative_url = f"/{clean_key}" if clean_key.startswith('media/') else f"/media/{clean_key}"
            return Response({
                'img_url': relative_url
            }, status=HTTP_201_CREATED)

        return Response({
            'img_url': default_storage.url(image_url)
        }, status=HTTP_201_CREATED)"""

if old_image_return in spu_code:
    spu_code = spu_code.replace(old_image_return, new_image_return, 1)

perform_update_code = """    def perform_update(self, serializer):
        instance = serializer.save()
        sku_ids = list(instance.sku_set.values_list('id', flat=True))
        def _trigger_detail_refresh():
            for sku_id in sku_ids:
                get_detail_html.delay(sku_id=sku_id)
        transaction.on_commit(_trigger_detail_refresh)
"""

if "def perform_update" not in spu_code:
    # insert before def brand
    pos = spu_code.find("    def brand(self,request):")
    if pos != -1:
        spu_code = spu_code[:pos] + perform_update_code + "\n" + spu_code[pos:]

with open(spu_view_file, "w", encoding="utf-8") as f:
    f.write(spu_code)
print("SpusViewSet.py updated.")

# 2. Update brand_serializer.py
brand_s_file = os.path.join("shop", "apps", "shop_admin", "serializers", "brand_serializer.py")
with open(brand_s_file, "r", encoding="utf-8") as f:
    brand_s_code = f.read()

new_brand_s_content = '''#!/user/bin/env python3
# -*- coding: utf-8 -*-
from django.db import transaction
from rest_framework import serializers

from celery_tasks.static_details.tasks import generate_static_index, get_detail_html
from goods.models import Brand
from shop_admin.storage import delete_stored_file, save_upload


class BrandSerializer(serializers.ModelSerializer):
    """Brand serializer using the project's configured Django storage."""

    class Meta:
        model = Brand
        fields = "__all__"

    def create(self, validated_data):
        instance = super().create(validated_data)
        transaction.on_commit(lambda: generate_static_index.delay())
        return instance

    def update(self, instance, validated_data):
        request = self.context.get("request")
        uploaded_file = request.FILES.get("logo") if request else None
        old_name = instance.logo.name if uploaded_file else None

        if uploaded_file is not None:
            logo_name = save_upload(uploaded_file, "brands")
            validated_data["logo"] = logo_name

        try:
            instance = super().update(instance, validated_data)
        except Exception:
            if uploaded_file is not None:
                delete_stored_file(validated_data.get("logo"))
            raise

        if old_name:
            delete_stored_file(old_name)

        sku_ids = list(instance.spu_set.values_list("sku__id", flat=True))
        def _trigger_brand_refresh():
            generate_static_index.delay()
            for sku_id in sku_ids:
                if sku_id:
                    get_detail_html.delay(sku_id=sku_id)
        transaction.on_commit(_trigger_brand_refresh)
        return instance
'''
with open(brand_s_file, "w", encoding="utf-8") as f:
    f.write(new_brand_s_content)
print("brand_serializer.py updated.")

# 3. Update image_serializer.py
img_s_file = os.path.join("shop", "apps", "shop_admin", "serializers", "image_serializer.py")
with open(img_s_file, "r", encoding="utf-8") as f:
    img_s_code = f.read()

if "from django.db import transaction" not in img_s_code:
    img_s_code = "from django.db import transaction\n" + img_s_code

# Replace get_detail_html.delay(sku_id=image.sku_id) with transaction.on_commit
img_s_code = img_s_code.replace(
    "        get_detail_html.delay(sku_id=image.sku_id)\n        return image",
    "        sku_id = image.sku_id\n        transaction.on_commit(lambda: get_detail_html.delay(sku_id=sku_id))\n        return image"
)
img_s_code = img_s_code.replace(
    "        get_detail_html.delay(sku_id=instance.sku_id)\n        return instance",
    "        sku_id = instance.sku_id\n        transaction.on_commit(lambda: get_detail_html.delay(sku_id=sku_id))\n        return instance"
)

with open(img_s_file, "w", encoding="utf-8") as f:
    f.write(img_s_code)
print("image_serializer.py updated.")
