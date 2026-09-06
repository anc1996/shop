#!/user/bin/env python3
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
