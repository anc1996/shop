# -*- coding: utf-8 -*-
"""Shop Agent API 视图层（含 OpenAPI 3.0 Schema 声明）。"""

from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import AgentService
from .tools import TOOL_DEFINITIONS


class AgentChatRequestSerializer(serializers.Serializer):
    query = serializers.CharField(required=False, allow_blank=True, help_text="用户提问内容")
    history = serializers.ListField(
        child=serializers.DictField(), required=False, default=list, help_text="历史对话记录"
    )


class AgentResponseSerializer(serializers.Serializer):
    code = serializers.IntegerField()
    message = serializers.CharField()
    data = serializers.DictField()


class AgentChatView(APIView):
    """智能 Agent 对话接口（POST /agent/chat/）。"""

    permission_classes = [AllowAny]

    @extend_schema(
        request=AgentChatRequestSerializer,
        responses={200: AgentResponseSerializer},
        summary="智能 Agent 对话",
        tags=["Agent"],
    )
    def post(self, request):
        query = request.data.get("query", "")
        history = request.data.get("history", [])
        user = (
            request.user
            if getattr(request, "user", None) and request.user.is_authenticated
            else None
        )
        result = AgentService.chat(query, history=history, user=user)
        return Response(
            {"code": 0, "message": "success", "data": result},
            status=status.HTTP_200_OK,
        )


class AgentToolsView(APIView):
    """获取 Agent 注册的可用工具清单（GET /agent/tools/）。"""

    permission_classes = [AllowAny]

    @extend_schema(
        responses={200: OpenApiTypes.OBJECT},
        summary="获取 Agent 工具清单",
        tags=["Agent"],
    )
    def get(self, request):
        return Response(
            {
                "code": 0,
                "message": "success",
                "data": {"tools": TOOL_DEFINITIONS, "count": len(TOOL_DEFINITIONS)},
            },
            status=status.HTTP_200_OK,
        )
