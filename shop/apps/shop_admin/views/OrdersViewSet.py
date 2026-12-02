#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""后台订单管理视图集。"""

from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema, extend_schema_view
from rest_framework import status as http_status
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from orders.models import OrderInfo
from shop_admin.serializers.PageNum import PageNum
from shop_admin.serializers.order_serializer import OrderInfoSerializer, OrderStatusSerializer


@extend_schema_view(
    retrieve=extend_schema(
        parameters=[
            OpenApiParameter(
                name="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="订单编号 (order_id)",
            )
        ]
    ),
)
class OrderViewSet(ReadOnlyModelViewSet):
    """订单管理"""

    serializer_class = OrderInfoSerializer
    pagination_class = PageNum
    permission_classes = [IsAdminUser]
    lookup_field = "order_id"
    lookup_url_kwarg = "pk"

    def get_queryset(self):
        keyword = self.request.query_params.get("keyword")
        if not keyword:
            return OrderInfo.objects.all()
        return OrderInfo.objects.filter(order_id__icontains=keyword)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="订单编号 (order_id)",
            )
        ],
        request=OrderStatusSerializer,
        responses={200: OrderStatusSerializer},
    )
    @action(methods=["put"], detail=True)
    def status(self, request, pk):
        """修改订单状态"""
        order = self.get_object()
        order_status = request.data.get("status")
        if order_status not in OrderInfo.ORDER_STATUS_ENUM.values():
            return Response({"error": "参数有误"}, status=http_status.HTTP_400_BAD_REQUEST)
        serializer = OrderStatusSerializer(instance=order, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"order_id": order.order_id, "status": order.status})
