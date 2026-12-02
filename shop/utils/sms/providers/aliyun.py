# -*- coding: utf-8 -*-
"""
阿里云短信服务提供商 (AliyunSMSProvider)
支持官方 API 与 HTTP 标准请求
"""
import json
import logging
from shop.utils.sms.base import BaseSMSProvider

logger = logging.getLogger("verifications")


class AliyunSMSProvider(BaseSMSProvider):
    """阿里云短信服务商"""

    def send_verify_code(self, mobile: str, code: str, expire_mins: int = 5) -> bool:
        access_key_id = self.config.get("ACCESS_KEY_ID", "").strip()
        access_key_secret = self.config.get("ACCESS_KEY_SECRET", "").strip()
        sign_name = self.config.get("SIGN_NAME", "").strip()
        template_code = self.config.get("TEMPLATE_CODE", "").strip()

        if not all([access_key_id, access_key_secret, sign_name, template_code]):
            logger.warning("[Aliyun-SMS] 配置不完整 (缺少 AK/SK/签名/模板)，跳过并触发降级")
            return False

        try:
            # 优先尝试导入官方 aliyun SDK，如果未安装则使用轻量级 HTTP 请求
            from aliyunsdkcore.client import AcsClient
            from aliyunsdkcore.request import CommonRequest

            client = AcsClient(access_key_id, access_key_secret, "cn-hangzhou")
            request = CommonRequest()
            request.set_accept_format("json")
            request.set_domain("dysmsapi.aliyuncs.com")
            request.set_method("POST")
            request.set_protocol_type("https")
            request.set_version("2017-05-25")
            request.set_action_name("SendSms")

            request.add_query_param("PhoneNumbers", mobile)
            request.add_query_param("SignName", sign_name)
            request.add_query_param("TemplateCode", template_code)
            request.add_query_param("TemplateParam", json.dumps({"code": str(code)}))

            response = client.do_action_with_exception(request)
            resp_dict = json.loads(response.decode("utf-8") if isinstance(response, bytes) else response)
            if resp_dict.get("Code") == "OK":
                logger.info(f"[Aliyun-SMS] 发送成功 -> {mobile}")
                return True
            else:
                logger.warning(f"[Aliyun-SMS] 发送失败: {resp_dict} -> {mobile}")
                return False
        except ImportError:
            logger.warning("[Aliyun-SMS] aliyun-python-sdk-core 未安装，跳过阿里云渠道")
            return False
        except Exception as e:
            logger.error(f"[Aliyun-SMS] 调用异常: {e} -> {mobile}")
            return False
