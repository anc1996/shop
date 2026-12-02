# -*- coding: utf-8 -*-
import logging
from celery_tasks.main import celery_app
from celery_tasks.send_sms_code import constants
from shop.utils.sms.gateway import SMSGateway

logger = logging.getLogger("verifications")


@celery_app.task(bind=True, name="ccp_send_sms_code", retry_backoff=2, max_retries=4)
def ccp_send_sms_code(self, mobile, sms_code):
    """
    异步短信验证码任务 (通过 SMSGateway 自动降级网关分发)
    保持 ccp_send_sms_code 别名不变，确保 Celery 队列路由 100% 兼容

    :param mobile: 手机号
    :param sms_code: 短信验证码
    :return: 成功 0；失败 -1
    """
    if constants.SMS_CODE_REDIS_EXPIRES < 60:
        expire = 1
    else:
        expire = constants.SMS_CODE_REDIS_EXPIRES // 60

    try:
        ok = SMSGateway.send_code(mobile=mobile, code=sms_code, expire_mins=expire)
        if ok:
            return 0
        else:
            raise RuntimeError(f"All SMS providers failed to send code to {mobile}")
    except Exception as e:
        logger.error(f"[Celery-SMS] 任务失败，准备重试: {e}")
        raise self.retry(exc=e, max_retries=2)
