# -*- coding: utf-8 -*-
"""Shop Agent API 视图层
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from .services import AgentService
from .tools import TOOL_DEFINITIONS


class AgentChatView(APIView):
    """智能 Agent 对话接口

    POST /agent/chat/
    请求体:
        {
            "query": "帮我查一下Apple电脑",
            "history": []
        }
    """
    permission_classes = [AllowAny]

    def post(self, request):
        query = request.data.get("query", "")
        history = request.data.get("history", [])
        user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None

        result = AgentService.chat(query, history=history, user=user)
        return Response({
            "code": 0,
            "message": "success",
            "data": result
        }, status=status.HTTP_200_OK)


class AgentToolsView(APIView):
    """获取 Agent 注册的可用工具清单（OpenAI Function Calling 格式）

    GET /agent/tools/
    """
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "tools": TOOL_DEFINITIONS,
                "count": len(TOOL_DEFINITIONS)
            }
        }, status=status.HTTP_200_OK)
