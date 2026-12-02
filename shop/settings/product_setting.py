# -*- coding: utf-8 -*-
"""Shop 生产环境配置（继承自 shop.settings.base）。"""

import os

from .base import *  # noqa: F401, F403
from .base import _env_bool

DEBUG = _env_bool("DEBUG", False)
SECURE_SSL_REDIRECT = _env_bool("SECURE_SSL_REDIRECT", False)
SESSION_COOKIE_SECURE = _env_bool("SESSION_COOKIE_SECURE", False)
CSRF_COOKIE_SECURE = _env_bool("CSRF_COOKIE_SECURE", False)
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0"))
