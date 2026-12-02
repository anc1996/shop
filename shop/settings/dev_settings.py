# -*- coding: utf-8 -*-
"""Shop 开发与本地运行配置（继承自 shop.settings.base）。"""

from .base import *  # noqa: F401, F403
from .base import _LOG_DIR, _env_bool

DEBUG = _env_bool("DEBUG", True)

CRONJOBS = [
    (
        "*/100 * * * *",
        "contents.crons.generate_static_index_html",
        ">> " + str(_LOG_DIR / "crontab.log"),
    ),
]
