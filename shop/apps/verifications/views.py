# -*- coding: utf-8 -*-
import logging
import random
import re
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.views import View
from django_redis import get_redis_connection

from celery_tasks.send_sms_code.tasks import ccp_send_sms_code
from celery_tasks.email.tasks import send_register_email_code
from . import constants
from .libs.captcha.captcha import captcha
from shop.utils.response_code import RETCODE

logger = logging.getLogger("verifications")


class ImageCodeView(View):
    """图形验证码"""

    def get(self, request, uuid):
        """
        :param request: 请求对象
        :param uuid: 通用唯一识别码
        :return: image/jpg
        """
        text, image = captcha.generate_captcha()
        redis_conn = get_redis_connection("VerifyCode")
        redis_conn.setex(f"img_{uuid}", constants.IMAGE_CODE_REDIS_EXPIRES, text)
        return HttpResponse(image, content_type="image/jpg")


class SMSCodeView(View):
    """短信验证码 (通过 SMSGateway 多服务商自动降级分发)"""

    def get(self, request, mobile):
        """
        :param request:
        :param mobile: 手机号
        :return: JSON
        """
        image_code_client = request.GET.get("image_code")
        uuid = request.GET.get("uuid")

        if not all([image_code_client, uuid]):
            return HttpResponseForbidden("缺少参数")

        redis_conn = get_redis_connection("VerifyCode")

        # 频控：60s 内是否重复发送
        send_flag = redis_conn.get(f"send_flag_{mobile}")
        if send_flag:
            return JsonResponse({"code": RETCODE.THROTTLINGERR, "errmsg": "发送短信验证码频繁"})

        # 图形验证码校验
        image_code_server = redis_conn.get(f"img_{uuid}")
        if image_code_server is None:
            return JsonResponse({"code": RETCODE.IMAGECODEERR, "errmsg": "图形验证码已失效"})

        try:
            redis_conn.delete(f"img_{uuid}")
        except Exception as e:
            logger.error(e)

        image_code_server = image_code_server.decode()
        if image_code_client.lower() != image_code_server.lower():
            return JsonResponse({"code": RETCODE.IMAGECODEERR, "errmsg": "输入图形验证码错误"})

        # 生成 4 位随机验证码
        sms_code = "%04d" % random.randint(0, 9999)
        logger.info(f"mobile={mobile}, sms_code={sms_code}")

        # Redis Pipeline 写入验证码与频控标记
        pl = redis_conn.pipeline()
        pl.setex(f"sms_{mobile}", constants.SMS_CODE_REDIS_EXPIRES, sms_code)
        pl.setex(f"send_flag_{mobile}", constants.SEND_SMS_CODE_INTERVAL, 1)
        pl.execute()

        # Celery 异步投递 (任务内部通过 SMSGateway 自适应降级处理)
        ccp_send_sms_code.delay(mobile, sms_code)

        return JsonResponse({"code": RETCODE.OK, "errmsg": "发送短信验证码成功"})


class EmailCodeView(View):
    """邮箱验证码 (支持免手机邮箱注册与多通道邮件分发)"""

    def get(self, request, email):
        """
        :param request:
        :param email: 目标邮箱
        :return: JSON
        """
        image_code_client = request.GET.get("image_code")
        uuid = request.GET.get("uuid")

        if not all([image_code_client, uuid]):
            return HttpResponseForbidden("缺少参数")

        if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", email):
            return HttpResponseForbidden("无效的邮箱地址")

        redis_conn = get_redis_connection("VerifyCode")

        # 频控检查：60s 冷却标记
        send_flag = redis_conn.get(f"send_flag_email_{email}")
        if send_flag:
            return JsonResponse({"code": RETCODE.THROTTLINGERR, "errmsg": "发送邮箱验证码频繁"})

        # 校验图形验证码
        image_code_server = redis_conn.get(f"img_{uuid}")
        if image_code_server is None:
            return JsonResponse({"code": RETCODE.IMAGECODEERR, "errmsg": "图形验证码已失效"})

        try:
            redis_conn.delete(f"img_{uuid}")
        except Exception as e:
            logger.error(e)

        image_code_server = image_code_server.decode()
        if image_code_client.lower() != image_code_server.lower():
            return JsonResponse({"code": RETCODE.IMAGECODEERR, "errmsg": "输入图形验证码错误"})

        # 生成 6 位随机邮箱验证码
        email_code = "%06d" % random.randint(0, 999999)
        logger.info(f"email={email}, email_code={email_code}")

        # Redis Pipeline 存储
        pl = redis_conn.pipeline()
        pl.setex(f"email_{email}", constants.EMAIL_CODE_REDIS_EXPIRES, email_code)
        pl.setex(f"send_flag_email_{email}", constants.SEND_EMAIL_CODE_INTERVAL, 1)
        pl.execute()

        # Celery 异步邮件发送
        expire_mins = max(1, constants.EMAIL_CODE_REDIS_EXPIRES // 60)
        send_register_email_code.delay(email, email_code, expire_mins=expire_mins)

        return JsonResponse({"code": RETCODE.OK, "errmsg": "发送邮箱验证码成功"})
