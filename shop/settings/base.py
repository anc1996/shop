# -*- coding: utf-8 -*-
"""
Shop 商城公共基础配置 (Python 3.13 + Django 6.1 + DRF 3.18)

统一承载开发与生产环境的公共配置项；具体环境差异由 dev_settings.py /
product_setting.py 继承覆盖。所有敏感凭据均通过环境变量或被 .gitignore
忽略的本地 .env 文件注入，禁止硬编码第三方真实密钥。
"""

from __future__ import annotations

import datetime
import os
import sys
from pathlib import Path


def _load_env_file() -> None:
    """按优先级加载本地 .env 文件，不覆盖进程已显式注入的环境变量。"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_dir))
    candidates = [
        os.path.join(current_dir, ".env.dev"),
        os.path.join(current_dir, ".env"),
        os.path.join(project_root, ".env.dev"),
        os.path.join(project_root, ".env"),
    ]
    for env_path in candidates:
        if not os.path.exists(env_path):
            continue
        try:
            from dotenv import load_dotenv

            load_dotenv(env_path, override=False)
        except ImportError:
            with open(env_path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip()
                    if (val.startswith('"') and val.endswith('"')) or (
                        val.startswith("'") and val.endswith("'")
                    ):
                        val = val[1:-1]
                    os.environ.setdefault(key, val)
        break


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


_load_env_file()

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

_APPS_DIR = str(BASE_DIR / "apps")
if _APPS_DIR not in sys.path:
    sys.path.insert(0, _APPS_DIR)

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "dev-only-change-me-in-env-file-min-50-chars-shop-2026-placeholder",
)
DEBUG = _env_bool("DEBUG", False)

_allowed_hosts_raw = os.getenv(
    "ALLOWED_HOSTS", "*,192.168.20.5,127.0.0.1,localhost,shop.web"
)
ALLOWED_HOSTS = [h.strip() for h in _allowed_hosts_raw.split(",") if h.strip()]

_cors_origins_default = ",".join(
    [
        "http://127.0.0.1:80",
        "http://192.168.20.5:80",
        "http://127.0.0.1:8049",
        "http://192.168.20.5:8049",
        "http://127.0.0.1:8050",
        "http://192.168.20.5:8050",
        "http://127.0.0.1:8051",
        "http://192.168.20.5:8051",
        "http://127.0.0.1:8111",
        "http://192.168.20.5:8111",
    ]
)
CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", _cors_origins_default).split(",")
    if o.strip()
]
CORS_ALLOW_CREDENTIALS = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "haystack",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    "django_crontab",
    "users",
    "contents",
    "verifications",
    "oauth",
    "areas",
    "goods",
    "carts",
    "orders",
    "payment",
    "shop_admin",
    "agent",
]

AUTH_USER_MODEL = "users.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    # 注：既有前后端分离与模板 Ajax 表单未携带 CSRF Token，保持原行为兼容
    # "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "shop.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.jinja2.Jinja2",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "environment": "shop.utils.jinja2_env.jinja2_environment",
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "shop.wsgi.application"

_DB_HOST = os.getenv("SHOP_DB_HOST", "127.0.0.1")
_DB_PORT = os.getenv("SHOP_DB_PORT", "5432")
_DB_USER = os.getenv("SHOP_DB_USER", "root")
_DB_PASSWORD = os.getenv("SHOP_DB_PASSWORD", "")
_DB_NAME = os.getenv("SHOP_DB_NAME", "shop")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": _DB_HOST,
        "PORT": _DB_PORT,
        "USER": _DB_USER,
        "PASSWORD": _DB_PASSWORD,
        "NAME": _DB_NAME,
    },
    "slave": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.getenv("SHOP_DB_SLAVE_HOST", _DB_HOST),
        "PORT": os.getenv("SHOP_DB_SLAVE_PORT", _DB_PORT),
        "USER": os.getenv("SHOP_DB_SLAVE_USER", _DB_USER),
        "PASSWORD": os.getenv("SHOP_DB_SLAVE_PASSWORD", _DB_PASSWORD),
        "NAME": os.getenv("SHOP_DB_SLAVE_NAME", _DB_NAME),
    },
}

DATABASE_ROUTERS = ["shop.utils.db_router.MasterSlaveDBRouter"]

SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "session"

_REDIS_HOST = os.getenv("SHOP_REDIS_HOST", "127.0.0.1")
_REDIS_PORT = os.getenv("SHOP_REDIS_PORT", "6379")
_REDIS_PASSWORD = os.getenv("SHOP_REDIS_PASSWORD", "")


def _redis_cache(db_index: int) -> dict:
    options = {"CLIENT_CLASS": "django_redis.client.DefaultClient"}
    if _REDIS_PASSWORD:
        options["PASSWORD"] = _REDIS_PASSWORD
    return {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": f"redis://{_REDIS_HOST}:{_REDIS_PORT}/{db_index}",
        "OPTIONS": options,
    }


CACHES = {
    "default": _redis_cache(0),
    "session": _redis_cache(1),
    "VerifyCode": _redis_cache(2),
    "history": _redis_cache(3),
    "carts": _redis_cache(4),
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTHENTICATION_BACKENDS = ["users.utils.UsernameMobileAuthBackend"]
LOGIN_URL = "/login/"

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = str(PROJECT_ROOT / "nginx_static")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

_LOG_DIR = PROJECT_ROOT / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {"format": "%(levelname)s %(asctime)s %(module)s %(lineno)d %(message)s"},
        "simple": {"format": "%(levelname)s %(module)s %(lineno)d %(message)s"},
    },
    "filters": {
        "require_debug_true": {"()": "django.utils.log.RequireDebugTrue"},
    },
    "handlers": {
        "console": {
            "level": "DEBUG",
            "filters": ["require_debug_true"],
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
        "file": {
            "level": "INFO",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(_LOG_DIR / "shop.log"),
            "maxBytes": 300 * 1024 * 1024,
            "backupCount": 10,
            "formatter": "verbose",
        },
    },
    "loggers": {
        "django": {"handlers": ["console", "file"], "propagate": True, "level": "INFO"},
        "verifications": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
        "users": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
        "oauth": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
        "send_email": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
        "areas": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
        "goods": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
        "orders": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
        "payment": {"handlers": ["console", "file"], "propagate": False, "level": "DEBUG"},
    },
}

_REDIS_AUTH_PART = f":{_REDIS_PASSWORD}@" if _REDIS_PASSWORD else ""
_CELERY_BROKER_DEFAULT = f"redis://{_REDIS_AUTH_PART}{_REDIS_HOST}:{_REDIS_PORT}/2"
_CELERY_RESULT_DEFAULT = f"redis://{_REDIS_AUTH_PART}{_REDIS_HOST}:{_REDIS_PORT}/10"
CELERY_BROKER_URL = os.getenv("SHOP_CELERY_BROKER_URL", _CELERY_BROKER_DEFAULT)
CELERY_RESULT_BACKEND = os.getenv("SHOP_CELERY_RESULT_BACKEND", _CELERY_RESULT_DEFAULT)
CELERY_TIMEZONE = os.getenv("SHOP_CELERY_TIMEZONE", "Asia/Shanghai")
CELERY_TASK_DEFAULT_QUEUE = "shop"
CELERY_TASK_ROUTES = {
    "get_detail_html": {"queue": "shop"},
    "generate_static_index": {"queue": "shop"},
    "send_verify_email": {"queue": "shop"},
    "send_register_email_code": {"queue": "shop"},
    "ccp_send_sms_code": {"queue": "shop"},
}
CELERY_BEAT_SCHEDULE = {
    "shop-generate-static-index": {
        "task": "generate_static_index",
        "schedule": int(os.getenv("SHOP_STATIC_INDEX_INTERVAL", "600")),
        "options": {"queue": "shop"},
    },
}
celery_broker_url = CELERY_BROKER_URL
celery_result_backend = CELERY_RESULT_BACKEND

accountSid = os.getenv("CLOOPEN_ACCOUNT_SID", "")
accountToken = os.getenv("CLOOPEN_AUTH_TOKEN", "")
appId = os.getenv("CLOOPEN_APP_ID", "")

QQ_CLIENT_ID = os.getenv("QQ_CLIENT_ID", "")
QQ_CLIENT_SECRET = os.getenv("QQ_CLIENT_SECRET", "")
QQ_REDIRECT_URI = os.getenv("QQ_REDIRECT_URI", "http://ov-vo.cn/oauth_callback")

_EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
_EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
_EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", os.getenv("SHOP_EMAIL_HOST_PASSWORD", ""))
MAILERS = {
    "default": {
        "BACKEND": _EMAIL_BACKEND,
        "OPTIONS": {
            "host": os.getenv("EMAIL_HOST", "smtp.qq.com"),
            "port": int(os.getenv("EMAIL_PORT", "465")),
            "username": _EMAIL_HOST_USER,
            "password": _EMAIL_HOST_PASSWORD,
            "use_ssl": _env_bool("EMAIL_USE_SSL", True),
            "use_tls": _env_bool("EMAIL_USE_TLS", False),
            "timeout": int(os.getenv("EMAIL_TIMEOUT", "30")),
        },
    }
}
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", _EMAIL_HOST_USER)
EMAIL_FROM = DEFAULT_FROM_EMAIL
EMAIL_MAX_RECIPIENTS = int(os.getenv("EMAIL_MAX_RECIPIENTS", "50"))
EMAIL_VERIFY_URL = os.getenv("EMAIL_VERIFY_URL", "http://192.168.20.5:8049/emails/verification/")

ALIPAY_APPID = os.getenv("ALIPAY_APPID", "9021000136698047")
ALIPAY_DEBUG = _env_bool("ALIPAY_DEBUG", True)
ALIPAY_VERBOSE = _env_bool("ALIPAY_VERBOSE", True)
ALIPAY_URL = os.getenv("ALIPAY_URL", "https://openapi-sandbox.dl.alipaydev.com/gateway.do")
ALIPAY_RETURN_URL = os.getenv("ALIPAY_RETURN_URL", "http://ov-vo.cn/payment/status/")

MINIO_ENABLED = _env_bool("SHOP_USE_MINIO", True)
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://127.0.0.1:9000").rstrip("/")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "shop-media")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "")

AWS_ACCESS_KEY_ID = MINIO_ACCESS_KEY
AWS_SECRET_ACCESS_KEY = MINIO_SECRET_KEY
AWS_STORAGE_BUCKET_NAME = MINIO_BUCKET
AWS_S3_ENDPOINT_URL = MINIO_ENDPOINT
AWS_S3_REGION_NAME = os.getenv("MINIO_REGION", "us-east-1")
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_S3_ADDRESSING_STYLE = "path"
AWS_DEFAULT_ACL = None
AWS_QUERYSTRING_AUTH = _env_bool("AWS_QUERYSTRING_AUTH", False)
AWS_FILE_OVERWRITE = False
AWS_LOCATION = ""

_FILE_STORAGE_BACKEND = "shop.utils.storage.HybridMinIOStorage"
USE_RELATIVE_MEDIA_URL = _env_bool("USE_RELATIVE_MEDIA_URL", True)
MEDIA_PUBLIC_BASE_URL = os.getenv("MEDIA_PUBLIC_BASE_URL", "").rstrip("/")

STORAGES = {
    "default": {"BACKEND": _FILE_STORAGE_BACKEND},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

_SHOP_ES_URL = os.getenv("SHOP_ES_URL", "https://127.0.0.1:9200")
_SHOP_ES_USER = os.getenv("SHOP_ES_USER", "elastic")
_SHOP_ES_PASSWORD = os.getenv("SHOP_ES_PASSWORD", "")
_SHOP_ES_CA_CERTS = os.getenv("SHOP_ES_CA_CERTS", "/etc/wagtailblog3/es9-certs/ca.crt")
_SHOP_ES_KWARGS: dict = {"verify_certs": bool(_SHOP_ES_CA_CERTS)}
if _SHOP_ES_CA_CERTS:
    _SHOP_ES_KWARGS["ca_certs"] = _SHOP_ES_CA_CERTS
if _SHOP_ES_USER and _SHOP_ES_PASSWORD:
    _SHOP_ES_KWARGS["basic_auth"] = (_SHOP_ES_USER, _SHOP_ES_PASSWORD)

HAYSTACK_CONNECTIONS = {
    "default": {
        "ENGINE": "shop.utils.haystack_es9.Elasticsearch9SearchEngine",
        "URL": _SHOP_ES_URL,
        "INDEX_NAME": os.getenv("SHOP_ES_INDEX_NAME", "shop"),
        "KWARGS": _SHOP_ES_KWARGS,
    },
}
HAYSTACK_SIGNAL_PROCESSOR = "haystack.signals.RealtimeSignalProcessor"
HAYSTACK_SEARCH_RESULTS_PER_PAGE = 20

CRONJOBS = [
    (
        "*/10 * * * *",
        "contents.crons.generate_static_index_html",
        ">> " + str(_LOG_DIR / "crontab.log"),
    ),
]
CRONTAB_COMMAND_PREFIX = "LANG_ALL=zh_cn.UTF-8"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "shop.utils.jwt_auth.JSONWebTokenAuthentication",
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/day",
        "user": "1000/day",
    },
    "EXCEPTION_HANDLER": "rest_framework.views.exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

JWT_AUTH = {
    "JWT_EXPIRATION_DELTA": datetime.timedelta(days=1),
    "JWT_RESPONSE_PAYLOAD_HANDLER": "shop_admin.utils.jwt_response_payload_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Shop API",
    "DESCRIPTION": "Shop 电商平台 API 接口文档 (Django 6.1 + DRF 3.18 / OpenAPI 3.0)",
    "VERSION": "2.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

EMAIL_CODE_REDIS_EXPIRES = int(os.getenv("EMAIL_CODE_REDIS_EXPIRES", "300"))
SEND_EMAIL_CODE_INTERVAL = int(os.getenv("SEND_EMAIL_CODE_INTERVAL", "60"))

SMS_ACTIVE_PROVIDER = os.getenv("SMS_ACTIVE_PROVIDER", "mock")
SMS_FALLBACK_PROVIDERS = [
    p.strip()
    for p in os.getenv("SMS_FALLBACK_PROVIDERS", "cloopen,mock").split(",")
    if p.strip()
]
SMS_PROVIDER_CONFIGS = {
    "mock": {"CONSOLE_OUTPUT": True},
    "cloopen": {
        "ACCOUNT_SID": accountSid,
        "AUTH_TOKEN": accountToken,
        "APP_ID": appId,
        "TEMPLATE_ID": os.getenv("CLOOPEN_TEMPLATE_ID", "1"),
    },
    "aliyun": {
        "ACCESS_KEY_ID": os.getenv("ALIYUN_SMS_AK", ""),
        "ACCESS_KEY_SECRET": os.getenv("ALIYUN_SMS_SK", ""),
        "SIGN_NAME": os.getenv("ALIYUN_SMS_SIGN", "Shop商城"),
        "TEMPLATE_CODE": os.getenv("ALIYUN_SMS_TEMPLATE", ""),
    },
    "tencent": {
        "SECRET_ID": os.getenv("TENCENT_SMS_SECRET_ID", ""),
        "SECRET_KEY": os.getenv("TENCENT_SMS_SECRET_KEY", ""),
        "APP_ID": os.getenv("TENCENT_SMS_APP_ID", ""),
        "SIGN_NAME": os.getenv("TENCENT_SMS_SIGN", "Shop商城"),
        "TEMPLATE_ID": os.getenv("TENCENT_SMS_TEMPLATE_ID", ""),
    },
    "luosimao": {
        "API_KEY": os.getenv("LUOSIMAO_API_KEY", ""),
        "SIGN_NAME": os.getenv("LUOSIMAO_SMS_SIGN", "Shop商城"),
    },
}
