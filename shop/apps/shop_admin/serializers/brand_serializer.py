#!/user/bin/env python3
# -*- coding: utf-8 -*-
from rest_framework import serializers

from goods.models import Brand
from shop_admin.storage import delete_stored_file, save_upload


class BrandSerializer(serializers.ModelSerializer):
    """Brand serializer using the project's configured Django storage."""

    class Meta:
        model = Brand
        fields = "__all__"

    def update(self, instance, validated_data):
        request = self.context.get("request")
        uploaded_file = request.FILES.get("logo") if request else None
        if uploaded_file is None:
            return super().update(instance, validated_data)

        old_name = instance.logo.name
        logo_name = save_upload(uploaded_file, "brands")
        try:
            validated_data["logo"] = logo_name
            instance = super().update(instance, validated_data)
        except Exception:
            delete_stored_file(logo_name)
            raise
        delete_stored_file(old_name)
        return instance

