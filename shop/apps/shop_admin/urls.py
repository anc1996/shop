#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shop 后台管理 DRF 路由配置（OpenAPI 3.0 统一由 drf-spectacular 驱动）。"""

from django.urls import include, path, re_path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.routers import DefaultRouter

from shop.utils.jwt_auth import obtain_jwt_token
from shop_admin.views import (
    AdminViewSet,
    BrandsViewSet,
    ChannelsViewSet,
    GroupViewSet,
    OptionsViewSet,
    OrdersViewSet,
    PermissionViewSet,
    SkuViewSet,
    SpecsViewSet,
    SpusViewSet,
    UsersView,
    imageViewSet,
    statistical,
)

urlpatterns = [
    re_path(r"^authorizations/$", obtain_jwt_token),
    re_path(r"^statistical/total_count/$", statistical.UserTotalCountView.as_view()),
    re_path(r"^statistical/day_increment/$", statistical.UserDayCountView.as_view()),
    re_path(r"^statistical/day_active/$", statistical.UserActiveCountView.as_view()),
    re_path(r"^statistical/day_orders/$", statistical.UserOrderCountView.as_view()),
    re_path(r"^statistical/month_increment/$", statistical.UserMonthCountView.as_view()),
    re_path(r"^statistical/goods_day_views/$", statistical.GoodsDayView.as_view()),
    re_path(r"^users/$", UsersView.UserView.as_view()),
    re_path(r"^goods/simple/$", SpecsViewSet.SpecsView.as_view({"get": "simple"})),
    re_path(r"^skus/simple/$", imageViewSet.ImagesView.as_view({"get": "simple"})),
    re_path(r"^goods/(?P<pk>\d+)/specs/$", SkuViewSet.SKUView.as_view({"get": "specs"})),
    re_path(r"^goods/channel_types/$", ChannelsViewSet.ChannelTypesView.as_view()),
    re_path(r"^goods/categories/$", ChannelsViewSet.ChannelCategoriesView.as_view()),
    re_path(r"^goods/brands/simple/$", SpusViewSet.SPUGoodsView.as_view({"get": "brand"})),
    re_path(r"^goods/channel/categories/$", SpusViewSet.SPUGoodsView.as_view({"get": "channel"})),
    re_path(r"^goods/channel/categories/(?P<pk>\d+)/$", SpusViewSet.SPUGoodsView.as_view({"get": "SecondChannel"})),
    re_path(r"^goods/images/$", SpusViewSet.SPUGoodsView.as_view({"post": "image"})),
    re_path(r"^goods/specs/simple/$", OptionsViewSet.Optionsimple.as_view()),
    re_path(r"^permission/content_types/$", PermissionViewSet.PermissionView.as_view({"get": "content_types"})),
    re_path(r"^permission/simple/$", GroupViewSet.GroupView.as_view({"get": "simple"})),
    re_path(r"^permission/groups/simple/$", AdminViewSet.AdminView.as_view({"get": "simple"})),
    path("api-auth/", include("rest_framework.urls", namespace="rest_framework")),
    # OpenAPI 3.0 文档 (drf-spectacular 统一提供，兼容原 swagger/redoc 路径)
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("schema/swagger-ui/", SpectacularSwaggerView.as_view(url_name="shop_admin:schema"), name="swagger-ui-spectacular"),
    path("schema/redoc/", SpectacularRedocView.as_view(url_name="shop_admin:schema"), name="redoc-spectacular"),
    path("swagger/", SpectacularSwaggerView.as_view(url_name="shop_admin:schema"), name="schema-swagger-ui"),
    path("swagger-docs/", SpectacularRedocView.as_view(url_name="shop_admin:schema"), name="schema-redoc"),
]

router = DefaultRouter()
router.register("goods/specs", SpecsViewSet.SpecsView, basename="specs")
router.register("skus/images", imageViewSet.ImagesView, basename="images")
router.register("skus", SkuViewSet.SKUView, basename="skus")
router.register("goods/channels", ChannelsViewSet.ChannelViewSet, basename="channels")
router.register("goods/brands", BrandsViewSet.BrandViewSet, basename="brands")
router.register("goods", SpusViewSet.SPUGoodsView, basename="spu")
router.register("specs/options", OptionsViewSet.OptionViewSet, basename="options")
router.register("orders", OrdersViewSet.OrderViewSet, basename="orders")
router.register("permission/perms", PermissionViewSet.PermissionView, basename="perms")
router.register("permission/groups", GroupViewSet.GroupView, basename="groups")
router.register("permission/admins", AdminViewSet.AdminView, basename="admin")

urlpatterns += router.urls
