# -*- coding: utf-8 -*-
"""Shop Agent 智能工具集 (Function Calling Tools)

提供与商城核心业务（商品检索、详情查询、订单状态、热门推荐等）的工具调用。
支持直接函数调用和 OpenAI 规范的 Function Calling 声明。
"""

import json
from decimal import Decimal
from django.db.models import Q
from goods.models import SKU, GoodsCategory, GoodsVisitCount
from orders.models import OrderInfo, OrderGoods


def search_goods(keyword="", category_id=None, min_price=None, max_price=None, page=1, page_size=10):
    """根据关键词、分类或价格区间检索商品"""
    qs = SKU.objects.filter(is_launched=True)
    if keyword:
        qs = qs.filter(Q(name__icontains=keyword) | Q(caption__icontains=keyword))
    if category_id:
        qs = qs.filter(category_id=category_id)
    if min_price is not None:
        try:
            qs = qs.filter(price__gte=Decimal(str(min_price)))
        except Exception:
            pass
    if max_price is not None:
        try:
            qs = qs.filter(price__lte=Decimal(str(max_price)))
        except Exception:
            pass

    total = qs.count()
    start = (page - 1) * page_size
    end = start + page_size
    items = qs.order_by("-sales", "id")[start:end]

    results = []
    for s in items:
        img_url = ""
        if s.default_image:
            try:
                img_url = s.default_image.url
            except Exception:
                img_url = str(s.default_image)
        results.append({
            "sku_id": s.id,
            "name": s.name,
            "caption": s.caption,
            "price": float(s.price),
            "stock": s.stock,
            "sales": s.sales,
            "category_id": s.category_id,
            "image_url": img_url,
        })
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": results
    }


def get_sku_detail(sku_id):
    """查询单个 SKU 商品的详细信息，包含规格、库存、图片等"""
    try:
        sku = SKU.objects.get(id=sku_id, is_launched=True)
    except SKU.DoesNotExist:
        return {"error": f"商品 SKU ID {sku_id} 不存在或已下架"}

    img_url = ""
    if sku.default_image:
        try:
            img_url = sku.default_image.url
        except Exception:
            img_url = str(sku.default_image)

    specs = []
    for spec_rel in sku.specs.all():
        specs.append({
            "spec_name": spec_rel.spec.name,
            "option_value": spec_rel.option.value
        })

    return {
        "sku_id": sku.id,
        "spu_id": sku.spu_id,
        "name": sku.name,
        "caption": sku.caption,
        "price": float(sku.price),
        "cost_price": float(sku.cost_price),
        "stock": sku.stock,
        "sales": sku.sales,
        "comments": sku.comments,
        "image_url": img_url,
        "specs": specs,
    }


def query_order_status(order_id):
    """查询订单基本信息及商品明细"""
    try:
        order = OrderInfo.objects.get(order_id=order_id)
    except OrderInfo.DoesNotExist:
        return {"error": f"订单号 {order_id} 不存在"}

    goods_list = []
    for og in order.skus.all():
        goods_list.append({
            "sku_id": og.sku_id,
            "sku_name": og.sku.name,
            "count": og.count,
            "price": float(og.price),
        })

    pay_methods = {1: "货到付款", 2: "支付宝"}
    order_statuses = {
        1: "待支付",
        2: "待发货",
        3: "待收货",
        4: "待评价",
        5: "已完成",
        6: "已取消"
    }

    return {
        "order_id": str(order.order_id),
        "total_count": order.total_count,
        "total_amount": float(order.total_amount),
        "freight": float(order.freight),
        "pay_method": pay_methods.get(order.pay_method, "未知"),
        "status": order_statuses.get(order.status, "未知"),
        "create_time": order.create_time.strftime("%Y-%m-%d %H:%M:%S") if order.create_time else "",
        "goods": goods_list
    }


def get_hot_goods(category_id=None, limit=5):
    """获取热销/推荐商品"""
    qs = SKU.objects.filter(is_launched=True)
    if category_id:
        qs = qs.filter(category_id=category_id)
    items = qs.order_by("-sales", "-comments")[:limit]
    results = []
    for s in items:
        img_url = ""
        if s.default_image:
            try:
                img_url = s.default_image.url
            except Exception:
                img_url = str(s.default_image)
        results.append({
            "sku_id": s.id,
            "name": s.name,
            "price": float(s.price),
            "sales": s.sales,
            "image_url": img_url
        })
    return {"items": results}


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_goods",
            "description": "在商城搜索商品，支持按商品名或标题关键词、分类、价格范围过滤",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词，例如 'iPhone', 'MacBook', '手机'"},
                    "category_id": {"type": "integer", "description": "商品分类ID（可选）"},
                    "min_price": {"type": "number", "description": "最低价格（可选）"},
                    "max_price": {"type": "number", "description": "最高价格（可选）"},
                    "page": {"type": "integer", "description": "页码，默认1"},
                    "page_size": {"type": "integer", "description": "每页条数，默认10"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_sku_detail",
            "description": "获取指定商品的完整详情信息，包含价格、库存、规格参数及图片",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku_id": {"type": "integer", "description": "商品 SKU 编号"}
                },
                "required": ["sku_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_order_status",
            "description": "查询商城的订单状态、支付方式、物流进度与订单包含的商品列表",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "订单编号"}
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_hot_goods",
            "description": "获取商城的销量最高或热门推荐商品列表",
            "parameters": {
                "type": "object",
                "properties": {
                    "category_id": {"type": "integer", "description": "分类ID（可选）"},
                    "limit": {"type": "integer", "description": "返回数量，默认5"}
                },
                "required": []
            }
        }
    }
]

TOOL_FUNCTION_MAP = {
    "search_goods": search_goods,
    "get_sku_detail": get_sku_detail,
    "query_order_status": query_order_status,
    "get_hot_goods": get_hot_goods
}
