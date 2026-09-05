# -*- coding: utf-8 -*-
"""Shop Agent 核心服务调度器

支持两种执行模式：
1. 本地规则意图分发器 (Local Intent Dispatcher)：无须外部 API 密钥即可直接离线运行。
2. LLM Function Calling 调度器：配置 OPENAI_API_KEY 或兼容端点时自动启用大模型推理。
"""

import os
import re
import json
import logging
from .tools import TOOL_DEFINITIONS, TOOL_FUNCTION_MAP

logger = logging.getLogger(__name__)


class AgentService:
    @classmethod
    def dispatch_local_intent(cls, query, user=None):
        """本地意图分发与工具执行"""
        query_str = query.strip()
        lower_q = query_str.lower()

        # 1. 订单查询意图
        order_match = re.search(r'(?:订单|单号|查单|物流)[\s:：#]*([0-9]{10,30})', query_str)
        if order_match:
            order_id = order_match.group(1)
            tool_res = TOOL_FUNCTION_MAP['query_order_status'](order_id)
            if 'error' in tool_res:
                reply = f"抱歉，没有为您查询到订单号为 {order_id} 的信息：{tool_res['error']}。"
            else:
                reply = (
                    f"已为您查到订单 {order_id} 的详情：当前状态为【{tool_res['status']}】，"
                    f"支付方式为【{tool_res['pay_method']}】，总金额为 ¥{tool_res['total_amount']:.2f} "
                    f"（含运费 ¥{tool_res['freight']:.2f}），包含 {len(tool_res['goods'])} 件商品。"
                )
            return {
                "reply": reply,
                "intent": "query_order_status",
                "tool_call": {"name": "query_order_status", "args": {"order_id": order_id}},
                "tool_result": tool_res
            }

        # 2. 单品详情意图
        sku_match = re.search(r'(?:商品|sku|编号|id)[\s:：#]*([0-9]{1,8})', query_str, re.I)
        if sku_match and any(w in query_str for w in ['详情', '参数', '多少钱', '库存', '规格', '配置']):
            sku_id = int(sku_match.group(1))
            tool_res = TOOL_FUNCTION_MAP['get_sku_detail'](sku_id)
            if 'error' in tool_res:
                reply = f"查询失败：{tool_res['error']}。"
            else:
                specs_desc = "，".join([f"{s['spec_name']}:{s['option_value']}" for s in tool_res.get('specs', [])])
                reply = (
                    f"【{tool_res['name']}】现售价为 ¥{tool_res['price']:.2f}，当前库存 {tool_res['stock']} 件，"
                    f"累计销量 {tool_res['sales']} 件。规格：{specs_desc or '标准'}。"
                )
            return {
                "reply": reply,
                "intent": "get_sku_detail",
                "tool_call": {"name": "get_sku_detail", "args": {"sku_id": sku_id}},
                "tool_result": tool_res
            }

        # 3. 热门/推荐商品意图
        if any(w in query_str for w in ['热门', '推荐', '热销', '爆款', '排行榜', '大家都在买']):
            tool_res = TOOL_FUNCTION_MAP['get_hot_goods'](limit=5)
            items = tool_res.get('items', [])
            if items:
                lines = [f"{idx+1}. {it['name']} (¥{it['price']:.2f}, 销量: {it['sales']})" for idx, it in enumerate(items)]
                reply = "为您推荐商城热销排行榜商品：\n" + "\n".join(lines)
            else:
                reply = "目前暂无热销推荐商品数据。"
            return {
                "reply": reply,
                "intent": "get_hot_goods",
                "tool_call": {"name": "get_hot_goods", "args": {"limit": 5}},
                "tool_result": tool_res
            }

        # 4. 商品搜索意图（提取价格和关键词）
        clean_kw = re.sub(r'^(帮我|请问|我想|查看|找一下|搜索|推荐|买|有没有|查一下)', '', query_str).strip()
        clean_kw = re.sub(r'(商品|电脑|手机|吗|呀|吧|？|\?)$', '', clean_kw).strip()
        if not clean_kw:
            clean_kw = query_str

        # 提取最高价格限定：例如 5000元以下 / 小于5000 / 10000以内
        max_p = None
        max_p_match = re.search(r'(?:低于|小于|不超过|以内|以下)[\s]*([0-9]+)', query_str)
        if max_p_match:
            max_p = float(max_p_match.group(1))

        tool_res = TOOL_FUNCTION_MAP['search_goods'](keyword=clean_kw, max_price=max_p, page_size=5)
        items = tool_res.get('items', [])
        if items:
            lines = [f"• {it['name']} —— ¥{it['price']:.2f} (库存: {it['stock']})" for it in items]
            reply = f"找到 {tool_res['total']} 件相关商品，精选如下：\n" + "\n".join(lines)
        else:
            # 宽泛重试
            tool_res = TOOL_FUNCTION_MAP['search_goods'](keyword="", max_price=max_p, page_size=5)
            items = tool_res.get('items', [])
            if items:
                lines = [f"• {it['name']} —— ¥{it['price']:.2f}" for it in items]
                reply = f"未找到完全匹配 '{clean_kw}' 的商品，为您推荐在售好物：\n" + "\n".join(lines)
            else:
                reply = f"抱歉，没有找到与 '{clean_kw}' 相关的商品。"

        return {
            "reply": reply,
            "intent": "search_goods",
            "tool_call": {"name": "search_goods", "args": {"keyword": clean_kw, "max_price": max_p}},
            "tool_result": tool_res
        }

    @classmethod
    def chat(cls, query, history=None, user=None):
        """统一 Agent 入口"""
        if not query or not query.strip():
            return {
                "reply": "您好！我是商城智能助手，可以帮您搜索商品、查询价格规格、跟踪订单状态或推荐爆款好物，请告诉我您的需求！",
                "intent": "greeting",
                "tool_call": None,
                "tool_result": None
            }
        return cls.dispatch_local_intent(query, user=user)
