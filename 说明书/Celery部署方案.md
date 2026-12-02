# Shop Celery 部署方案（2026-12 最新基线）

## 1. 范围与运行环境

- **工作目录**：`/mnt/f/openclaw/workspace/Django/shop`（与 Windows `F:\openclaw\workspace\Django\shop` 同源）
- **Conda 环境**：`/root/anaconda3/envs/shop313`（`Python 3.13.18` + `Celery 5.7.0` + `Django 6.1.3`）
- **Broker & Result Backend**：原生 **Redis 8.12**（`127.0.0.1:6379/2` 与 `127.0.0.1:6379/10`）
- **关联服务**：PostgreSQL 18.7（`postgresql-home.service`）、RustFS 1.0.4（`rustfs.service`）、Elasticsearch 9.5.7（`wagtailblog3-es9`）

## 2. 注册任务清单（`celery_tasks/main.py`）

- `generate_static_index`：生成商城静态首页 `shop/static/index.html`（Beat 默认每 600 秒调度一次）
- `get_detail_html`：生成指定 SKU 的静态详情页 `shop/static/detail/<sku_id>.html`
- `send_verify_email`：发送邮箱激活验证链接
- `send_register_email_code`：发送邮箱注册/登录验证码
- `ccp_send_sms_code`：通过多渠道短信网关发送手机验证码

全部任务默认路由至独立队列 `shop`，避免与同机 `wagtailblog3` 的 `maintenance` 队列混淆。

## 3. systemd 服务配置

- **环境变量文件**：`/etc/shop/shop-celery.env`（`chmod 600`，含 `DJANGO_SETTINGS_MODULE`、Redis、RustFS S3 凭据、ES9 连接与 CA 证书路径）
- **Worker 单元**：`/etc/systemd/system/shop-celery-worker.service`
  - `WorkingDirectory=/mnt/f/openclaw/workspace/Django/shop`
  - `ExecStart=/root/anaconda3/envs/shop313/bin/python -m celery -A celery_tasks.main:celery_app worker --loglevel=INFO --hostname=shop-worker@%H --queues=shop --concurrency=2 --max-tasks-per-child=1000`
- **Beat 单元**：`/etc/systemd/system/shop-celery-beat.service`
  - `WorkingDirectory=/mnt/f/openclaw/workspace/Django/shop`
  - `ExecStart=/root/anaconda3/envs/shop313/bin/python -m celery -A celery_tasks.main:celery_app beat --loglevel=INFO --schedule=/var/lib/shop/celerybeat-schedule`

## 4. 常用运维与验收命令

```bash
# 查看 Worker / Beat 状态与最近日志
systemctl status shop-celery-worker.service shop-celery-beat.service --no-pager
journalctl -u shop-celery-worker.service -n 50 --no-pager

# 重载并重启
systemctl daemon-reload
systemctl restart shop-celery-worker.service shop-celery-beat.service

# 校验 Celery 任务注册（需加载环境变量）
cd /mnt/f/openclaw/workspace/Django/shop
set -a && source /etc/shop/shop-celery.env && set +a
/root/anaconda3/envs/shop313/bin/python -c "from celery_tasks.main import celery_app; print(sorted(k for k in celery_app.tasks if not k.startswith('celery.')))"
```
