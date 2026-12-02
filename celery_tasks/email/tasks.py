# -*- coding: utf-8 -*-
import logging
from django.core.mail import send_mail
from django.conf import settings
from celery_tasks.main import celery_app

logger = logging.getLogger("send_email")


@celery_app.task(bind=True, name="send_verify_email", retry_backoff=3, max_retries=4)
def send_verify_email(self, to_email, verify_url):
    """
    发送激活链接邮件 (保持旧有业务逻辑兼容)
    """
    subject = "shop商城邮箱验证"
    html_message = (
        "<p>尊敬的用户您好！</p>"
        "<p>感谢您使用shop商城。</p>"
        f"<p>您的邮箱为：{to_email}。请点击此链接激活您的邮箱：</p>"
        f'<p><a href="{verify_url}">{verify_url}</a></p>'
    )
    try:
        send_mail(
            subject=subject,
            message="",
            from_email=settings.EMAIL_FROM,
            recipient_list=[to_email],
            html_message=html_message,
        )
    except Exception as e:
        logger.error(f"发送激活邮件失败: {e}")
        raise self.retry(exc=e, max_retries=3)


@celery_app.task(bind=True, name="send_register_email_code", retry_backoff=2, max_retries=3)
def send_register_email_code(self, to_email, code, expire_mins=5):
    """
    发送注册/登录数字验证码邮件

    :param to_email: 目标邮箱
    :param code: 4位或6位数字验证码
    :param expire_mins: 有效分钟数
    """
    subject = "【Shop商城】注册验证码"
    html_message = (
        "<div style='padding: 20px; font-family: sans-serif; background-color: #f9f9f9;'>"
        "  <div style='max-width: 500px; margin: 0 auto; background: #fff; padding: 24px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);'>"
        "    <h2 style='color: #2b7de9; margin-top: 0;'>Shop 商城账号验证</h2>"
        f"    <p>您好！您正在申请注册或验证 Shop 商城账号，您的验证码为：</p>"
        f"    <div style='font-size: 28px; font-weight: bold; letter-spacing: 4px; color: #e53e3e; text-align: center; margin: 20px 0; padding: 10px; background: #fff5f5; border-radius: 6px;'>{code}</div>"
        f"    <p style='color: #666; font-size: 13px;'>验证码有效期为 {expire_mins} 分钟。如非本人操作，请忽略此邮件。</p>"
        "  </div>"
        "</div>"
    )
    text_message = f"【Shop商城】您的验证码是 {code}，有效期 {expire_mins} 分钟，请勿泄露给他人。"
    try:
        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.EMAIL_FROM,
            recipient_list=[to_email],
            html_message=html_message,
        )
        logger.info(f"成功向 {to_email} 发送注册验证码")
        return 0
    except Exception as e:
        logger.error(f"发送邮箱验证码失败 [{to_email}]: {e}")
        raise self.retry(exc=e, max_retries=3)
