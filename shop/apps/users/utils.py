# -*- coding: utf-8 -*-
import re
from django.contrib.auth.backends import ModelBackend
from django.conf import settings
from itsdangerous import URLSafeTimedSerializer as Serializer
from itsdangerous import BadData
from users.constants import VERIFY_EMAIL_TOKEN_EXPIRES
from users.models import User

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
MOBILE_REGEX = re.compile(r"^1[3-9]\d{9}$")


def generate_verify_email_url(user_id, user_email):
    """生成邮箱激活链接"""
    s = Serializer(settings.SECRET_KEY)
    data = {"user_id": user_id, "email": user_email}
    ciphertext = s.dumps(data)
    token = ciphertext.decode() if isinstance(ciphertext, bytes) else ciphertext
    verify_url = settings.EMAIL_VERIFY_URL + "?token=" + token
    return verify_url


def check_verify_email_token(token):
    """解密 token 获取 user 对象"""
    s = Serializer(settings.SECRET_KEY)
    try:
        data = s.loads(token, max_age=VERIFY_EMAIL_TOKEN_EXPIRES)
    except BadData:
        return None
    else:
        user_id = data.get("user_id")
        email = data.get("email")
        try:
            user = User.objects.get(id=user_id, email=email)
        except User.DoesNotExist:
            return None
        else:
            return user


def get_user_by_account(account):
    """
    通过多维账号（邮箱/手机号/用户名）获取普通用户
    """
    if not account:
        return None
    try:
        if EMAIL_REGEX.match(account):
            return User.objects.filter(email=account).first()
        elif MOBILE_REGEX.match(account):
            return User.objects.filter(mobile=account).first()
        else:
            return User.objects.filter(username=account).first()
    except Exception:
        return None


def get_super_user_by_account(account):
    """
    通过多维账号（邮箱/手机号/用户名）获取后台管理员用户 (is_staff=True)
    """
    if not account:
        return None
    try:
        if EMAIL_REGEX.match(account):
            return User.objects.filter(email=account, is_staff=True).first()
        elif MOBILE_REGEX.match(account):
            return User.objects.filter(mobile=account, is_staff=True).first()
        else:
            return User.objects.filter(username=account, is_staff=True).first()
    except Exception:
        return None


class UsernameMobileEmailAuthBackend(ModelBackend):
    """多凭据自适应用户认证后端 (支持用户名、手机号、邮箱)"""

    def authenticate(self, request=None, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        if request is not None:
            user = get_user_by_account(username)
        else:
            # request 为 None 时，优先尝试管理员，兼容后台 JWT 登录与通用 API/测试认证
            user = get_super_user_by_account(username) or get_user_by_account(username)

        if user and user.check_password(password):
            return user
        return None


# 保持旧名称兼容
UsernameMobileAuthBackend = UsernameMobileEmailAuthBackend
