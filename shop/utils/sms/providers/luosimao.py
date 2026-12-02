# -*- coding: utf-8 -*-
"""
螺丝帽 (Luosimao) 短信服务提供商 (LuosimaoSMSProvider)
极简 HTTP REST 接口，免装庞大第三方 SDK
"""
import logging
import requests
from shop.utils.sms.base import BaseSMSProvider

logger = logging.getLogger("verifications")


class LuosimaoSMSProvider(BaseSMSProvider):
    """螺丝帽短信服务商"""

    API_URL = "https://sms-api.luosimao.com/v1/send.json"

    def send_verify_code(self, mobile: str, code: str, expire_mins: int = 5) -> bool:
        api_key = self.config.get("API_KEY", "").strip()
        sign = self.config.get("SIGN_NAME", "Shop商城").strip()
        if not api_key:
            logger.warning("[Luosimao-SMS] 未配置 API_KEY，跳过并触发降级")
            return False

        message = f"您的验证码是：{code}，请在{expire_mins}分钟内填写。【{sign}】"
        try:
            resp = requests.post(
                self.API_URL,
                auth=("api", f"key-{api_key}"),
                data={"mobile": mobile, "message": message},
                timeout=5,
            )
            res_json = resp.json()
            if res_json.get("error") == 0:
                logger.info(f"[Luosimao-SMS] 发送成功 -> {mobile}")
                return True
            else:
                logger.warning(f"[Luosimao-SMS] 发送失败: {res_json} -> {mobile}")
                return False
        except Exception as e:
            logger.error(f"[Luosimao-SMS] 请求异常: {e} -> {mobile}")
            return False
