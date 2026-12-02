# -*- coding: utf-8 -*-
"""
腾讯云短信服务提供商 (TencentSMSProvider)
"""
import logging
from shop.utils.sms.base import BaseSMSProvider

logger = logging.getLogger("verifications")


class TencentSMSProvider(BaseSMSProvider):
    """腾讯云短信服务商"""

    def send_verify_code(self, mobile: str, code: str, expire_mins: int = 5) -> bool:
        secret_id = self.config.get("SECRET_ID", "").strip()
        secret_key = self.config.get("SECRET_KEY", "").strip()
        app_id = self.config.get("APP_ID", "").strip()
        sign_name = self.config.get("SIGN_NAME", "").strip()
        template_id = self.config.get("TEMPLATE_ID", "").strip()

        if not all([secret_id, secret_key, app_id, sign_name, template_id]):
            logger.warning("[Tencent-SMS] 配置不完整 (缺少 SecretId/Key/AppId/签名/模板)，跳过并触发降级")
            return False

        try:
            from tencentcloud.common import credential
            from tencentcloud.sms.v20210111 import sms_client, models

            cred = credential.Credential(secret_id, secret_key)
            client = sms_client.SmsClient(cred, "ap-guangzhou")

            req = models.SendSmsRequest()
            req.SmsSdkAppId = str(app_id)
            req.SignName = sign_name
            req.TemplateId = str(template_id)
            req.TemplateParamSet = [str(code), str(expire_mins)]
            # 格式化手机号 (添加国家码 +86)
            clean_mobile = mobile if mobile.startswith("+") else f"+86{mobile}"
            req.PhoneNumberSet = [clean_mobile]

            resp = client.SendSms(req)
            status_set = resp.SendStatusSet or []
            if status_set and status_set[0].Code == "Ok":
                logger.info(f"[Tencent-SMS] 发送成功 -> {mobile}")
                return True
            else:
                msg = status_set[0].Message if status_set else "No status returned"
                logger.warning(f"[Tencent-SMS] 发送失败: {msg} -> {mobile}")
                return False
        except ImportError:
            logger.warning("[Tencent-SMS] tencentcloud-sdk-python 未安装，跳过腾讯云渠道")
            return False
        except Exception as e:
            logger.error(f"[Tencent-SMS] 调用异常: {e} -> {mobile}")
            return False
