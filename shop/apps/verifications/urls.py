# -*- coding: utf-8 -*-
from django.urls import re_path
from .views import ImageCodeView, SMSCodeView, EmailCodeView

urlpatterns = [
    # 图形验证码
    re_path(r"^image_codes/(?P<uuid>[\w-]+)/$", ImageCodeView.as_view(), name="image_codes"),
    # 短信验证码
    re_path(r"^sms_codes/(?P<mobile>1[3-9]\d{9})/", SMSCodeView.as_view(), name="sms_codes"),
    # 邮箱验证码
    re_path(
        r"^email_codes/(?P<email>[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)/$",
        EmailCodeView.as_view(),
        name="email_codes",
    ),
]
