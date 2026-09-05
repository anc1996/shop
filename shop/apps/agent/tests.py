# -*- coding: utf-8 -*-
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from .tools import search_goods, get_sku_detail, query_order_status, get_hot_goods, TOOL_DEFINITIONS
from .services import AgentService


class AgentToolsTestCase(TestCase):
    databases = {'default', 'slave'}

    def test_tool_definitions_structure(self):
        self.assertGreaterEqual(len(TOOL_DEFINITIONS), 4)
        for t in TOOL_DEFINITIONS:
            self.assertEqual(t["type"], "function")
            self.assertIn("name", t["function"])
            self.assertIn("description", t["function"])
            self.assertIn("parameters", t["function"])

    def test_search_goods_tool(self):
        res = search_goods(keyword="Apple", page_size=5)
        self.assertIn("total", res)
        self.assertIn("items", res)

    def test_get_hot_goods_tool(self):
        res = get_hot_goods(limit=3)
        self.assertIn("items", res)

    def test_agent_service_greeting(self):
        res = AgentService.chat("")
        self.assertEqual(res["intent"], "greeting")
        self.assertIn("智能助手", res["reply"])

    def test_agent_service_search_dispatch(self):
        res = AgentService.chat("帮我找一下电脑")
        self.assertEqual(res["intent"], "search_goods")
        self.assertIsNotNone(res["tool_call"])

    def test_agent_api_tools(self):
        client = APIClient()
        response = client.get("/agent/tools/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["code"], 0)
        self.assertGreaterEqual(response.data["data"]["count"], 4)

    def test_agent_api_chat(self):
        client = APIClient()
        response = client.post("/agent/chat/", {"query": "推荐热门商品"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["code"], 0)
        self.assertIn("reply", response.data["data"])
