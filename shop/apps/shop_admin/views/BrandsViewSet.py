#!/user/bin/env python3
# -*- coding: utf-8 -*-
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.status import *
from rest_framework.viewsets import ModelViewSet
from goods.models import Brand
from shop_admin.storage import delete_stored_file
from shop_admin.serializers.PageNum import PageNum
from shop_admin.serializers.brand_serializer import BrandSerializer


class BrandViewSet(ModelViewSet):
    """频道管理视图集"""
    permission_classes = [IsAdminUser,]
    # 指定视图所使用的查询集
    queryset = Brand.objects.all()
    # # 指定分页器 进行分页返回
    pagination_class = PageNum
    # 指定序列化器类
    serializer_class = BrandSerializer


    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        image_url = instance.logo.name
        instance.delete()
        delete_stored_file(image_url)
        return Response(status=HTTP_204_NO_CONTENT)
