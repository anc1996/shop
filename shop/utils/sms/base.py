# -*- coding: utf-8 -*-
"""
统一短信服务提供商抽象基类 (BaseSMSProvider)
"""
from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseSMSProvider(ABC):
    """短信服务提供商抽象基类"""

    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config or {}

    @abstractmethod
    def send_verify_code(self, mobile: str, code: str, expire_mins: int = 5) -> bool:
        """
        发送短信验证码接口

        :param mobile: 11位手机号
        :param code: 数字验证码
        :param expire_mins: 有效分钟数
        :return: 成功返回 True，失败返回 False
        """
        raise NotImplementedError
