# -*- coding: utf-8 -*-
"""
统一短信网关 (SMSGateway)
支持根据配置动态调度服务商，具备通道异常自动降级 (Failover) 与容灾能力
"""
import logging
from typing import Dict, Type
from django.conf import settings
from shop.utils.sms.base import BaseSMSProvider
from shop.utils.sms.providers import (
    MockSMSProvider,
    CloopenSMSProvider,
    AliyunSMSProvider,
    TencentSMSProvider,
    LuosimaoSMSProvider,
)

logger = logging.getLogger("verifications")

PROVIDER_REGISTRY: Dict[str, Type[BaseSMSProvider]] = {
    "mock": MockSMSProvider,
    "cloopen": CloopenSMSProvider,
    "aliyun": AliyunSMSProvider,
    "tencent": TencentSMSProvider,
    "luosimao": LuosimaoSMSProvider,
}


class SMSGateway:
    """短信自愈与故障降级网关"""

    @classmethod
    def send_code(cls, mobile: str, code: str, expire_mins: int = 5) -> bool:
        """
        通过配置的服务商链条发送验证码，主渠道失败自动平滑降级

        :param mobile: 11位手机号
        :param code: 验证码
        :param expire_mins: 有效分钟数
        :return: 任一渠道发送成功即返回 True，全部失败返回 False
        """
        active_provider = getattr(settings, "SMS_ACTIVE_PROVIDER", "mock").strip().lower()
        fallback_raw = getattr(settings, "SMS_FALLBACK_PROVIDERS", ["mock"])
        if isinstance(fallback_raw, str):
            fallback_list = [p.strip().lower() for p in fallback_raw.split(",") if p.strip()]
        else:
            fallback_list = [str(p).strip().lower() for p in fallback_raw if str(p).strip()]

        # 组装优先尝试顺序：[主渠道, 备用渠道1, 备用渠道2...]，去重且保序
        provider_chain = []
        for name in [active_provider] + fallback_list:
            if name and name not in provider_chain:
                provider_chain.append(name)

        provider_configs = getattr(settings, "SMS_PROVIDER_CONFIGS", {})

        for provider_name in provider_chain:
            provider_cls = PROVIDER_REGISTRY.get(provider_name)
            if not provider_cls:
                logger.warning(f"[SMSGateway] 未注册的短信提供商: {provider_name}，跳过")
                continue

            config = provider_configs.get(provider_name, {})
            try:
                provider = provider_cls(config)
                success = provider.send_verify_code(mobile, code, expire_mins)
                if success:
                    logger.info(f"[SMSGateway] 短信发送成功 [渠道: {provider_name}] -> {mobile}")
                    return True
                else:
                    logger.warning(
                        f"[SMSGateway] 渠道 {provider_name} 发送未成功，尝试备用降级渠道..."
                    )
            except Exception as e:
                logger.error(
                    f"[SMSGateway] 渠道 {provider_name} 异常: {e}，尝试备用降级渠道..."
                )

        logger.critical(f"[SMSGateway] 告警: 所有配置的短信渠道均发送失败! 手机号: {mobile}")
        return False
