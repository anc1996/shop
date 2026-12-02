# -*- coding: utf-8 -*-
"""
双轨认证与多渠道网关自动化综合测试套件
"""
import os
import sys
import json
import uuid

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, "shop", "apps"))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "shop.settings.dev_settings")
import django
django.setup()

from django.test import Client
from django.contrib.auth import authenticate
from django_redis import get_redis_connection

from users.models import User
from shop.utils.sms.gateway import SMSGateway

print("==================================================")
print("  Dual-Track Auth & SMS Gateway Verification      ")
print("==================================================")

client = Client()
redis_conn = get_redis_connection("VerifyCode")

# 1. 验证 SMSGateway 多渠道网关分发 (Mock / Fallback)
print("\n[Test 1] Testing SMSGateway:")
test_mobile = "13911112222"
test_code = "8899"
ok = SMSGateway.send_code(test_mobile, test_code, expire_mins=2)
assert ok is True, "SMSGateway.send_code failed"
print("  >> PASSED: SMSGateway dispatched code successfully via active provider.")

# 2. 验证 Email 验证码发放视图 (EmailCodeView)
print("\n[Test 2] Testing EmailCodeView with Captcha validation & Redis storage:")
test_email = "test_dual_track@example.com"
test_uuid = str(uuid.uuid4())
img_code_text = "ABCD"

# 注入图形验证码到 Redis
redis_conn.set(f"img_{test_uuid}", img_code_text, ex=300)
# 清理可能存在的旧标记
redis_conn.delete(f"send_flag_email_{test_email}")
redis_conn.delete(f"email_{test_email}")

# 请求邮箱验证码
resp_email_code = client.get(f"/email_codes/{test_email}/?image_code={img_code_text}&uuid={test_uuid}")
data_email_code = json.loads(resp_email_code.content.decode("utf-8"))
print("  EmailCodeView Response:", data_email_code)
assert data_email_code.get("code") == "0", f"Unexpected code: {data_email_code}"

# 检查 Redis 是否保存了 6 位数字验证码
stored_email_code = redis_conn.get(f"email_{test_email}")
assert stored_email_code is not None, "Email code not found in Redis"
stored_code_str = stored_email_code.decode("utf-8")
print(f"  Stored Email Code in Redis: {stored_code_str}")
assert len(stored_code_str) == 6, f"Expected 6 digits, got {stored_code_str}"

# 验证频控 60s 重复发送拦截
resp_throttle = client.get(f"/email_codes/{test_email}/?image_code={img_code_text}&uuid={test_uuid}")
data_throttle = json.loads(resp_throttle.content.decode("utf-8"))
assert data_throttle.get("code") == "4002", f"Expected THROTTLINGERR (4002), got {data_throttle}"
print("  >> PASSED: EmailCodeView generates 6-digit code, saves to Redis, and throttles properly.")

# 3. 验证纯邮箱注册流程 (Track A: 免手机号)
print("\n[Test 3] Testing Email-Only User Registration (Track A):")
test_username_email = "email_user_99"
test_password = "Password123"

# 清理旧数据
User.objects.filter(username=test_username_email).delete()
User.objects.filter(email=test_email).delete()

reg_resp = client.post(
    "/register/",
    data={
        "username": test_username_email,
        "password": test_password,
        "password2": test_password,
        "email": test_email,
        "email_code": stored_code_str,
        "allow": "on",
    },
)
print(f"  RegisterView (Email) Response Status: {reg_resp.status_code}")
assert reg_resp.status_code == 302, f"Expected redirect 302, got {reg_resp.status_code}"

# 验证数据库中用户属性
created_user = User.objects.filter(username=test_username_email).first()
assert created_user is not None, "User not created in database"
assert created_user.email == test_email, f"Email mismatch: {created_user.email}"
assert created_user.email_active is True, "email_active should be True"
assert created_user.mobile is None, f"Expected mobile to be None, got {created_user.mobile}"
print(f"  >> PASSED: User '{test_username_email}' created with mobile=None, email={test_email}.")

# 4. 验证多凭证自适应登录 (使用邮箱登录)
print("\n[Test 4] Testing Multi-Credential Authentication (Login with Email):")
auth_user_by_email = authenticate(username=test_email, password=test_password)
assert auth_user_by_email is not None, "Failed to authenticate by email"
assert auth_user_by_email.username == test_username_email
print(f"  >> PASSED: Successfully authenticated user '{auth_user_by_email.username}' using email '{test_email}'.")

# 5. 验证传统手机号注册与登录 (Track B: 手机短信注册回归测试)
print("\n[Test 5] Testing Traditional Mobile User Registration & Login (Track B):")
test_mobile_user = "mobile_user_88"
test_mobile_num = "13800138999"
test_sms_code = "7766"

User.objects.filter(username=test_mobile_user).delete()
User.objects.filter(mobile=test_mobile_num).delete()

# 写入 Redis 短信验证码
redis_conn.set(f"sms_{test_mobile_num}", test_sms_code, ex=300)

reg_mobile_resp = client.post(
    "/register/",
    data={
        "username": test_mobile_user,
        "password": test_password,
        "password2": test_password,
        "mobile": test_mobile_num,
        "sms_code": test_sms_code,
        "allow": "on",
    },
)
assert reg_mobile_resp.status_code == 302, f"Expected 302 redirect, got {reg_mobile_resp.status_code}"

mobile_user_db = User.objects.filter(username=test_mobile_user).first()
assert mobile_user_db is not None, "Mobile user not created"
assert mobile_user_db.mobile == test_mobile_num

# 验证使用手机号登录
auth_user_by_mobile = authenticate(username=test_mobile_num, password=test_password)
assert auth_user_by_mobile is not None, "Failed to authenticate by mobile"
assert auth_user_by_mobile.username == test_mobile_user
print(f"  >> PASSED: Successfully registered and authenticated user using mobile '{test_mobile_num}'.")

# 6. 验证传统用户名登录
print("\n[Test 6] Testing Login by Username:")
auth_user_by_name = authenticate(username=test_username_email, password=test_password)
assert auth_user_by_name is not None, "Failed to authenticate by username"
assert auth_user_by_name.email == test_email
print(f"  >> PASSED: Successfully authenticated user using username '{test_username_email}'.")

# 7. 验证 EmailCountView
print("\n[Test 7] Testing EmailCountView:")
count_resp = client.get(f"/emails/{test_email}/count/")
count_data = json.loads(count_resp.content.decode("utf-8"))
print("  EmailCountView Response:", count_data)
assert count_data.get("count") == 1, f"Expected count=1, got {count_data.get('count')}"
print("  >> PASSED: EmailCountView correctly reports registered email count.")

# 清理测试创建的用户
User.objects.filter(username=test_username_email).delete()
User.objects.filter(username=test_mobile_user).delete()
redis_conn.delete(f"email_{test_email}")
redis_conn.delete(f"sms_{test_mobile_num}")
print("  >> Test users cleaned up cleanly.")

print("\n==================================================")
print("  ALL DUAL-TRACK AUTHENTICATION TESTS PASSED!     ")
print("==================================================")
