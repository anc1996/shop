# -*- coding: utf-8 -*-
"""
容联云通讯短信提供商 (CloopenSMSProvider)
复用既有 CCP 单例，保持旧版通道兼容
"""
import logging
from shop.utils.sms.base import BaseSMSProvider

logger = logging.getLogger("verifications")


class CloopenSMSProvider(BaseSMSProvider):
    """容联云通讯服务商"""

    def send_verify_code(self, mobile: str, code: str, expire_mins: int = 5) -> bool:
        template_id = str(self.config.get("TEMPLATE_ID", "1"))
        try:
            from verifications.libs.ronglian_sms_sdk.SendMessage import CCP
            ccp = CCP()
            # 容联云参数列表: [验证码, 有效分钟数]
            res = ccp.send_template_sms(mobile, [code, expire_mins], template_id)
            if res == 0:
                logger.info(f"[Cloopen-SMS] 发送成功 -> {mobile}")
                return True
            else:
                logger.warning(f"[Cloopen-SMS] 发送失败，返回码: {res} -> {mobile}")
                return False
        except Exception as e:
            logger.error(f"[Cloopen-SMS] 异常: {e}")
            return False
