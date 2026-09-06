from django.db import transaction
#!/user/bin/env python3
# -*- coding: utf-8 -*-
from rest_framework import serializers

from celery_tasks.static_details.tasks import get_detail_html
from goods.models import SKUImage, SKU
from shop_admin.storage import delete_stored_file, save_upload


class ImagesSerializer(serializers.ModelSerializer):
    """Serializer for SKU images backed by Django's configured storage."""

    class Meta:
        model = SKUImage
        fields = "__all__"

    def _uploaded_file(self, validated_data):
        request = self.context.get("request")
        uploaded_file = request.FILES.get("image") if request else None
        return uploaded_file or validated_data.pop("image", None)

    def create(self, validated_data):
        uploaded_file = self._uploaded_file(validated_data)
        if uploaded_file is None:
            raise serializers.ValidationError({"image": "An image file is required."})

        image_name = save_upload(uploaded_file, "sku")
        try:
            validated_data["image"] = image_name
            image = SKUImage.objects.create(**validated_data)
            SKU.objects.filter(id=image.sku_id).update(default_image=image_name)
        except Exception:
            delete_stored_file(image_name)
            raise
        sku_id = image.sku_id
        transaction.on_commit(lambda: get_detail_html.delay(sku_id=sku_id))
        return image

    def update(self, instance, validated_data):
        uploaded_file = self._uploaded_file(validated_data)
        if uploaded_file is None:
            return super().update(instance, validated_data)

        old_name = instance.image.name
        image_name = save_upload(uploaded_file, "sku")
        try:
            validated_data["image"] = image_name
            instance = super().update(instance, validated_data)
            SKU.objects.filter(id=instance.sku_id).update(default_image=image_name)
        except Exception:
            delete_stored_file(image_name)
            raise
        delete_stored_file(old_name)
        sku_id = instance.sku_id
        transaction.on_commit(lambda: get_detail_html.delay(sku_id=sku_id))
        return instance


class SkuSerializer(serializers.ModelSerializer):
    class Meta:
        model = SKU
        fields = ("id", "name")

