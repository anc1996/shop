#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""后台管理统计视图（含 OpenAPI 3.0 Schema 声明）。"""

from datetime import date, timedelta

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from goods.models import GoodsVisitCount
from orders.models import OrderInfo
from shop_admin.serializers.statistical import GoodsVisitCountSerializer
from users.models import User


class DateCountSerializer(serializers.Serializer):
    count = serializers.IntegerField(help_text="统计数量")
    date = serializers.DateField(help_text="统计日期")


class UserTotalCountView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(responses={200: DateCountSerializer}, summary="用户总量统计", tags=["统计"])
    def get(self, request):
        now_date = date.today()
        count = User.objects.filter(is_superuser=False).count()
        return Response({"count": count, "date": now_date})


class UserDayCountView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(responses={200: DateCountSerializer}, summary="当日新增用户统计", tags=["统计"])
    def get(self, request):
        now_date = date.today()
        count = User.objects.filter(date_joined__gte=now_date, is_superuser=False).count()
        return Response({"count": count, "date": now_date})


class UserActiveCountView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(responses={200: DateCountSerializer}, summary="日活跃用户统计", tags=["统计"])
    def get(self, request):
        now_date = date.today()
        count = User.objects.filter(last_login__gte=now_date, is_superuser=False).count()
        return Response({"count": count, "date": now_date})


class UserOrderCountView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(responses={200: DateCountSerializer}, summary="当日下单用户统计", tags=["统计"])
    def get(self, request):
        now_date = date.today()
        count = User.objects.filter(
            orders__create_time__gte=now_date,
            orders__status__in=[
                OrderInfo.ORDER_STATUS_ENUM["FINISHED"],
                OrderInfo.ORDER_STATUS_ENUM["UNCOMMENT"],
            ],
        ).count()
        return Response({"count": count, "date": now_date})


class UserMonthCountView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        responses={200: DateCountSerializer(many=True)},
        summary="当月每日新增用户统计",
        tags=["统计"],
    )
    def get(self, request):
        now_date = date.today()
        start_date = now_date.replace(day=1)
        month_days = (now_date - start_date).days
        date_list = []
        for i in range(month_days + 1):
            index_date = start_date + timedelta(days=i)
            cur_date = start_date + timedelta(days=i + 1)
            count = User.objects.filter(
                date_joined__gte=index_date, date_joined__lt=cur_date
            ).count()
            date_list.append({"count": count, "date": index_date})
        return Response(date_list)


class GoodsDayView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        responses={200: GoodsVisitCountSerializer(many=True)},
        summary="当日商品分类访问量统计",
        tags=["统计"],
    )
    def get(self, request):
        now_date = date.today()
        data = GoodsVisitCount.objects.filter(date=now_date)
        serializer = GoodsVisitCountSerializer(data, many=True)
        return Response(serializer.data)
