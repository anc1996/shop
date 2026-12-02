# -*- coding: utf-8 -*-
"""
本地测试与沙箱仿真短信提供商 (MockSMSProvider)
用于开发与测试环境，零费用、免联网、控制台直接打印验证码
"""
import logging
from shop.utils.sms.base import BaseSMSProvider

logger = logging.getLogger("verifications")


class MockSMSProvider(BaseSMSProvider):
    """本地沙箱模拟服务商"""

    def send_verify_code(self, mobile: str, code: str, expire_mins: int = 5) -> bool:
        msg = f"[MOCK-SMS] 手机号: {mobile} | 验证码: {code} | 有效期: {expire_mins}分钟"
        logger.info(msg)
        if self.config.get("CONSOLE_OUTPUT", True):
            print(f">>> {msg}")
        return True
