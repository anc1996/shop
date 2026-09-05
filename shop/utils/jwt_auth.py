# -*- coding: utf-8 -*-
"""
现代化 JWT 认证与 Token 颁发模块
兼容现代 Django (4.x / 5.x / 6.x) 与 Python 3.13，完美兼容既有前端客户端。
支持 Authorization: JWT <token> 与 Authorization: Bearer <token> 请求头格式。
"""
import datetime
import jwt
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from rest_framework import exceptions, status
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.response import Response


def jwt_payload_handler(user):
    username = user.get_username()
    payload = {
        'user_id': user.pk,
        'username': username,
        'exp': datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1),
    }
    if hasattr(user, 'email') and user.email:
        payload['email'] = user.email
    return payload


def jwt_encode_handler(payload):
    key = getattr(settings, 'SECRET_KEY', 'secret')
    return jwt.encode(payload, key, algorithm='HS256')


def jwt_decode_handler(token):
    key = getattr(settings, 'SECRET_KEY', 'secret')
    options = {
        'verify_exp': True,
    }
    return jwt.decode(token, key, algorithms=['HS256'], options=options)


class JSONWebTokenAuthentication(BaseAuthentication):
    """
    JWT 认证类
    客户端在请求头中携带：
    Authorization: JWT <token> 或 Authorization: Bearer <token>
    """
    def authenticate(self, request):
        auth = get_authorization_header(request).split()

        if not auth:
            return None

        if auth[0].lower() not in (b'jwt', b'bearer'):
            return None

        if len(auth) == 1:
            raise exceptions.AuthenticationFailed('Invalid Authorization header. No credentials provided.')
        elif len(auth) > 2:
            raise exceptions.AuthenticationFailed('Invalid Authorization header. Credentials string should not contain spaces.')

        try:
            token = auth[1].decode('utf-8')
        except UnicodeError:
            raise exceptions.AuthenticationFailed('Invalid Authorization header. Token string should not contain invalid characters.')

        return self.authenticate_credentials(token)

    def authenticate_credentials(self, token):
        try:
            payload = jwt_decode_handler(token)
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed('Signature has expired.')
        except jwt.DecodeError:
            raise exceptions.AuthenticationFailed('Error decoding signature.')
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed('Invalid token.')

        user_model = get_user_model()
        user_id = payload.get('user_id')
        if not user_id:
            raise exceptions.AuthenticationFailed('Invalid payload.')

        try:
            user = user_model.objects.get(pk=user_id)
        except user_model.DoesNotExist:
            raise exceptions.AuthenticationFailed('User does not exist.')

        if not user.is_active:
            raise exceptions.AuthenticationFailed('User account is disabled.')

        return (user, token)

    def authenticate_header(self, request):
        return 'JWT'


def obtain_jwt_token(request, *args, **kwargs):
    """
    惰性初始化的 obtain_jwt_token 视图，避免 DRF settings 初始化与 APIView 之间的循环导入
    """
    from rest_framework.views import APIView

    class ObtainView(APIView):
        permission_classes = ()
        authentication_classes = ()

        def post(self, req, *a, **kw):
            username = req.data.get('username')
            password = req.data.get('password')

            if not username or not password:
                return Response({'message': '请输入用户名和密码'}, status=status.HTTP_400_BAD_REQUEST)

            user = authenticate(username=username, password=password)
            if user is None:
                return Response({'message': '用户名或密码错误'}, status=status.HTTP_400_BAD_REQUEST)

            if not user.is_active:
                return Response({'message': '用户已被禁用'}, status=status.HTTP_400_BAD_REQUEST)

            payload = jwt_payload_handler(user)
            token = jwt_encode_handler(payload)

            handler_path = getattr(settings, 'JWT_AUTH', {}).get('JWT_RESPONSE_PAYLOAD_HANDLER', None)
            if handler_path:
                from django.utils.module_loading import import_string
                try:
                    handler = import_string(handler_path)
                    response_data = handler(token, user=user, request=req)
                except Exception:
                    response_data = {
                        'token': token,
                        'id': user.pk,
                        'username': user.get_username()
                    }
            else:
                response_data = {
                    'token': token,
                    'id': user.pk,
                    'username': user.get_username()
                }

            return Response(response_data, status=status.HTTP_200_OK)

    return ObtainView.as_view()(request, *args, **kwargs)
