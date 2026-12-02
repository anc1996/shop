# -*- coding: utf-8 -*-
"""
现代化 JWT 认证与 Token 颁发模块
兼容 Python 3.13 + Django 6.1 + DRF 3.18，完美兼容既有前端客户端。
支持 Authorization: JWT <token> 与 Authorization: Bearer <token> 请求头格式，
并向 drf-spectacular 自动注册 OpenAPI 3.0 认证方案。
"""

from __future__ import annotations

import datetime
import jwt
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from rest_framework import exceptions, serializers, status
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.response import Response

try:
    from drf_spectacular.extensions import OpenApiAuthenticationExtension
except ImportError:  # pragma: no cover
    OpenApiAuthenticationExtension = None


def jwt_payload_handler(user) -> dict:
    username = user.get_username()
    exp_delta = getattr(settings, "JWT_AUTH", {}).get(
        "JWT_EXPIRATION_DELTA", datetime.timedelta(days=1)
    )
    payload = {
        "user_id": user.pk,
        "username": username,
        "exp": datetime.datetime.now(datetime.timezone.utc) + exp_delta,
    }
    if hasattr(user, "email") and user.email:
        payload["email"] = user.email
    return payload


def jwt_encode_handler(payload: dict) -> str:
    key = getattr(settings, "SECRET_KEY", "secret")
    token = jwt.encode(payload, key, algorithm="HS256")
    return token.decode("utf-8") if isinstance(token, bytes) else token


def jwt_decode_handler(token: str) -> dict:
    key = getattr(settings, "SECRET_KEY", "secret")
    return jwt.decode(token, key, algorithms=["HS256"], options={"verify_exp": True})


class JSONWebTokenAuthentication(BaseAuthentication):
    """支持 Authorization: JWT <token> 或 Authorization: Bearer <token> 的 JWT 认证类。"""

    def authenticate(self, request):
        auth = get_authorization_header(request).split()
        if not auth:
            return None
        if auth[0].lower() not in (b"jwt", b"bearer"):
            return None
        if len(auth) == 1:
            raise exceptions.AuthenticationFailed(
                "Invalid Authorization header. No credentials provided."
            )
        if len(auth) > 2:
            raise exceptions.AuthenticationFailed(
                "Invalid Authorization header. Credentials string should not contain spaces."
            )
        try:
            token = auth[1].decode("utf-8")
        except UnicodeError as exc:
            raise exceptions.AuthenticationFailed(
                "Invalid Authorization header. Token string should not contain invalid characters."
            ) from exc
        return self.authenticate_credentials(token)

    def authenticate_credentials(self, token: str):
        try:
            payload = jwt_decode_handler(token)
        except jwt.ExpiredSignatureError as exc:
            raise exceptions.AuthenticationFailed("Signature has expired.") from exc
        except jwt.DecodeError as exc:
            raise exceptions.AuthenticationFailed("Error decoding signature.") from exc
        except jwt.InvalidTokenError as exc:
            raise exceptions.AuthenticationFailed("Invalid token.") from exc

        user_model = get_user_model()
        user_id = payload.get("user_id")
        if not user_id:
            raise exceptions.AuthenticationFailed("Invalid payload.")

        try:
            user = user_model.objects.get(pk=user_id)
        except user_model.DoesNotExist as exc:
            raise exceptions.AuthenticationFailed("User does not exist.") from exc

        if not user.is_active:
            raise exceptions.AuthenticationFailed("User account is disabled.")

        return (user, token)

    def authenticate_header(self, request) -> str:
        return "JWT"


if OpenApiAuthenticationExtension is not None:

    class JSONWebTokenAuthenticationScheme(OpenApiAuthenticationExtension):
        """向 drf-spectacular 注册自定义 JWT 认证方案。"""

        target_class = "shop.utils.jwt_auth.JSONWebTokenAuthentication"
        name = "JWTAuth"

        def get_security_definition(self, auto_schema):
            return {
                "type": "apiKey",
                "in": "header",
                "name": "Authorization",
                "description": "格式: `JWT <token>` 或 `Bearer <token>`",
            }


def obtain_jwt_token(request, *args, **kwargs):
    """惰性初始化的 obtain_jwt_token 视图，避免与 DRF settings 循环导入。"""
    from rest_framework.views import APIView

    class ObtainView(APIView):
        permission_classes = ()
        authentication_classes = ()

        def post(self, req, *a, **kw):
            username = req.data.get("username")
            password = req.data.get("password")

            if not username or not password:
                return Response(
                    {"message": "请输入用户名和密码"}, status=status.HTTP_400_BAD_REQUEST
                )

            user = authenticate(username=username, password=password)
            if user is None:
                return Response(
                    {"message": "用户名或密码错误"}, status=status.HTTP_400_BAD_REQUEST
                )

            if not user.is_active:
                return Response(
                    {"message": "用户已被禁用"}, status=status.HTTP_400_BAD_REQUEST
                )

            payload = jwt_payload_handler(user)
            token = jwt_encode_handler(payload)

            handler_path = getattr(settings, "JWT_AUTH", {}).get(
                "JWT_RESPONSE_PAYLOAD_HANDLER", None
            )
            if handler_path:
                from django.utils.module_loading import import_string

                try:
                    handler = import_string(handler_path)
                    response_data = handler(token, user=user, request=req)
                except Exception:
                    response_data = {
                        "token": token,
                        "id": user.pk,
                        "username": user.get_username(),
                    }
            else:
                response_data = {
                    "token": token,
                    "id": user.pk,
                    "username": user.get_username(),
                }

            return Response(response_data, status=status.HTTP_200_OK)

    return ObtainView.as_view()(request, *args, **kwargs)
