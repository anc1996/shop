#!/user/bin/env python3
# -*- coding: utf-8 -*-
from django.urls import path, re_path, include
from rest_framework import permissions
from rest_framework.routers import DefaultRouter
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

try:
    from shop.utils.jwt_auth import obtain_jwt_token
except ImportError:
    from rest_framework_jwt.views import obtain_jwt_token

try:
    from rest_framework.documentation import include_docs_urls
except ImportError:
    include_docs_urls = None

try:
    from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
    HAS_SPECTACULAR = True
except ImportError:
    HAS_SPECTACULAR = False

from shop_admin.views import statistical, UsersView, SpecsViewSet, imageViewSet, SkuViewSet, ChannelsViewSet, \
    BrandsViewSet, SpusViewSet, OptionsViewSet, OrdersViewSet, PermissionViewSet, GroupViewSet, AdminViewSet


schema_view = get_schema_view(
    openapi.Info(
        title="Shop API",
        default_version='v1',
        description="Shop API Swagger 文档",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="contact@snippets.local"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.IsAdminUser,),
)

urlpatterns = [
    # 后台登录
    re_path(r'^authorizations/$', obtain_jwt_token),
    # 数据统计-用户总量
    re_path(r'^statistical/total_count/$', statistical.UserTotalCountView.as_view()),
    # 数据统计-当日增用户统计
    re_path(r'^statistical/day_increment/$', statistical.UserDayCountView.as_view()),
    # 数据统计-当日活跃用户统计
    re_path(r'^statistical/day_active/$', statistical.UserActiveCountView.as_view()),
    # 数据统计-当日下单用户量统计
    re_path(r'^statistical/day_orders/$', statistical.UserOrderCountView.as_view()),
    # 数据统计-当月每天注册的用户量
    re_path(r'^statistical/month_increment/$', statistical.UserMonthCountView.as_view()),
    # 数据统计-当日每天用户访问商品分类的量
    re_path(r'^statistical/goods_day_views/$', statistical.GoodsDayView.as_view()),

    # 用户管理
    re_path(r'^users/$', UsersView.UserView.as_view()),

    # 商品管理-新增商品规格
    re_path(r'^goods/simple/$', SpecsViewSet.SpecsView.as_view({'get': 'simple'})),
    # 商品管理-新增SKU图片
    re_path(r'^skus/simple/$', imageViewSet.ImagesView.as_view({'get': 'simple'})),

    # 商品管理-获取SPU商品规格信息
    re_path(r'^goods/(?P<pk>\d+)/specs/$', SkuViewSet.SKUView.as_view({'get': 'specs'})),

    # 商品频道组
    re_path(r'^goods/channel_types/$', ChannelsViewSet.ChannelTypesView.as_view()),
    # 商品频道对应一级分类
    re_path(r'^goods/categories/$', ChannelsViewSet.ChannelCategoriesView.as_view()),

    # spu商品功能-查询所有品牌
    re_path(r'^goods/brands/simple/$', SpusViewSet.SPUGoodsView.as_view({'get': 'brand'})),

    # spu商品功能-查询一级分类
    re_path(r'^goods/channel/categories/$', SpusViewSet.SPUGoodsView.as_view({'get': 'channel'})),

    # spu商品功能-查询二级分类
    re_path(r'^goods/channel/categories/(?P<pk>\d+)/$', SpusViewSet.SPUGoodsView.as_view({'get': 'SecondChannel'})),

    # spu商品功能-上传图片
    re_path(r'^goods/images/$', SpusViewSet.SPUGoodsView.as_view({'post': 'image'})),

    # 规格选项-获取规格信息
    re_path(r'^goods/specs/simple/$', OptionsViewSet.Optionsimple.as_view()),

    # 权限管理-获取权限类型
    re_path(r'^permission/content_types/$', PermissionViewSet.PermissionView.as_view({'get': 'content_types'})),

    # 分组管理-保存分组表权限数据
    re_path(r'^permission/simple/$', GroupViewSet.GroupView.as_view({'get': 'simple'})),
    # 管理员管理-获取分组表数据
    re_path(r'^permission/groups/simple/$', AdminViewSet.AdminView.as_view({'get': 'simple'})),

    # drf认证：用于用户认证
    path(r'api-auth/', include('rest_framework.urls', namespace='rest_framework')),

    # drf_yasg Swagger 文档
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-spec'),
    re_path(r'^swagger/$', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    re_path(r'^swagger-docs/$', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

# coreapi 接口文档（旧版兼容，新版自动跳过）
if include_docs_urls:
    urlpatterns.append(re_path(r'^coreapi/', include_docs_urls(title='shop title')))

# drf-spectacular (OpenAPI 3.0 标准文档)
if HAS_SPECTACULAR:
    urlpatterns.extend([
        path('schema/', SpectacularAPIView.as_view(), name='schema'),
        path('schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='shop_admin:schema'), name='swagger-ui-spectacular'),
        path('schema/redoc/', SpectacularRedocView.as_view(url_name='shop_admin:schema'), name='redoc-spectacular'),
    ])

# 规格与管理路由器
router = DefaultRouter()
router.register('goods/specs', SpecsViewSet.SpecsView, basename='specs')
router.register('skus/images', imageViewSet.ImagesView, basename='images')
router.register('skus', SkuViewSet.SKUView, basename='skus')
router.register('goods/channels', ChannelsViewSet.ChannelViewSet, basename='channels')
router.register('goods/brands', BrandsViewSet.BrandViewSet, basename='brands')
router.register('goods', SpusViewSet.SPUGoodsView, basename='spu')
router.register('specs/options', OptionsViewSet.OptionViewSet, basename='options')
router.register('orders', OrdersViewSet.OrderViewSet, basename='orders')
router.register('permission/perms', PermissionViewSet.PermissionView, basename='perms')
router.register('permission/groups', GroupViewSet.GroupView, basename='groups')
router.register('permission/admins', AdminViewSet.AdminView, basename='admin')

urlpatterns += router.urls
