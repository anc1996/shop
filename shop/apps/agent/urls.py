# -*- coding: utf-8 -*-
from django.urls import path
from .views import AgentChatView, AgentToolsView

app_name = "agent"

urlpatterns = [
    path("chat/", AgentChatView.as_view(), name="chat"),
    path("tools/", AgentToolsView.as_view(), name="tools"),
]
