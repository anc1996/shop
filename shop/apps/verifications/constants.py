# -*- coding: utf-8 -*-
# 图形验证码有效期，单位：秒
IMAGE_CODE_REDIS_EXPIRES = 300

# 短信验证码有效期，单位：秒
SMS_CODE_REDIS_EXPIRES = 120

# 短信模板
SEND_SMS_TEMPLATE_ID = 1

# 60s内是否重复发送的标记
SEND_SMS_CODE_INTERVAL = 60

# 邮箱验证码有效期，单位：秒
EMAIL_CODE_REDIS_EXPIRES = 300

# 邮箱验证码60s防重发冷却时间
SEND_EMAIL_CODE_INTERVAL = 60
