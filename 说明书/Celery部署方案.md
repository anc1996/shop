# Shop Celery 部署方案

## 范围

本方案只管理 Shop 项目的 `celery_tasks`、worker 和 beat。服务器上其他项目（例如 Wagtail）的 Celery 进程、队列和 systemd 单元不修改、不停止，也不纳入 Shop 健康检查。

短信、支付宝、QQ 登录等第三方接口不在部署验证中主动调用。worker 只负责注册 Shop 任务；没有业务请求时不会向这些第三方服务发起请求。

## 当前任务

Shop 使用 Redis DB 2 作为 broker、Redis DB 10 作为结果后端，统一使用 `shop` 队列：

- `get_detail_html`：生成商品详情静态页
- `generate_static_index`：生成首页静态页（Beat 默认每 600 秒调度）
- `send_verify_email`：发送邮箱验证邮件
- `ccp_send_sms_code`：短信任务（仅在业务调用时访问第三方短信服务）

入口固定为 `celery_tasks.main:celery_app`，不要使用其他项目的 `-A` 参数。

## 当前基线（2026-09-01）

- `shop-celery-worker.service` 和 `shop-celery-beat.service` 已启用并处于运行状态。
- worker hostname 为 `shop-worker@ziliao`，只消费 `shop` 队列，并发数为 2。
- Redis broker 使用 DB 2，结果后端使用 DB 10；`inspect ping` 已确认 Shop worker
  在线。输出中出现的 `maintenance@ziliao` 属于其他项目，只作为旁观响应。
- `manage.py check`、`pip check`、数据库 `SELECT 1` 和 Redis 握手均已通过。
- Beat 能正常派发 `generate_static_index`，但旧任务曾因输出路径不存在失败。
  代码现已改为写入 Nginx 实际服务的 `shop/static/index.html`，并在写入前创建
  父目录；同步后必须重新执行内部 smoke test，未成功前不能标记 Celery 全绿。
- settings 中仍保留旧的 `CRONJOBS` 配置；迁移完成后应确认服务器没有重复的
  crontab，再单独清理配置，避免首页被重复生成。

## 配置约定

两套 Django settings 都定义了以下大写配置，并支持环境变量覆盖：

```text
SHOP_REDIS_HOST
SHOP_REDIS_PORT
SHOP_REDIS_PASSWORD
SHOP_CELERY_BROKER_URL
SHOP_CELERY_RESULT_BACKEND
SHOP_CELERY_TIMEZONE
SHOP_STATIC_INDEX_INTERVAL
```

旧的小写变量暂时保留为兼容别名，新代码必须使用大写变量。密码只放在服务器的 root-only EnvironmentFile，不写入 systemd unit、源码或日志。

## 安装和单进程验证

```bash
cd /home/source/Django/shop
conda activate shop
python -m pip check
python manage.py check
python -m celery -A celery_tasks.main:celery_app inspect ping --timeout=5
```

启动前必须看到 `manage.py check` 成功，并且 `inspect ping` 能返回 Shop worker。不能把其他项目的 worker 响应当作 Shop worker 响应。

## systemd 部署

1. 创建目录并复制 `deploy/systemd/shop-celery.env.example` 为 `/etc/shop/shop-celery.env`。
2. 填入服务器 Redis 密码，设置 `chmod 600 /etc/shop/shop-celery.env`。
3. 将 `deploy/systemd/shop-celery-worker.service` 和 `shop-celery-beat.service` 复制到 `/etc/systemd/system/`。
4. 执行 `systemctl daemon-reload`，再分别 `systemctl enable --now shop-celery-worker shop-celery-beat`。
5. 查看 `systemctl status` 和 `journalctl -u`，确认 hostname 以 `shop-worker@` 开头、队列为 `shop`。

worker 和 beat 分开运行，beat 使用 `/var/lib/shop/celerybeat-schedule`，避免与其他项目共享调度文件。

## 回滚

停止 Shop 单元：

```bash
systemctl disable --now shop-celery-beat shop-celery-worker
```

回滚只影响 Shop Celery，不操作 Wagtail 或其他第三方单元。若 Redis 或第三方接口异常，任务会按各自的 `max_retries` 重试；应先保留队列和日志，再决定是否清理失败任务。

## 验收

```bash
set -a
. /etc/shop/shop-celery.env
set +a
bash script/check_shop_services.sh
python -m celery -A celery_tasks.main:celery_app inspect registered
python -m celery -A celery_tasks.main:celery_app inspect active
```

不调用短信、支付宝或 QQ 登录接口的情况下，可使用 `generate_static_index` 或
`get_detail_html` 做内部任务 smoke test。首页验收还必须确认：

```bash
test -s shop/static/index.html
curl -sSI -H 'Host: shop.web' http://127.0.0.1:8049/index.html
```

健康脚本必须在 ping 输出中找到 shop-worker@；只有其他项目 worker 在线时应当
返回失败。业务回归通过前，不得删除旧的 Celery 配置或 FastDFS 回滚资源。


---

## 2026-09-05 Python 3.13 + Django 6 升级与 MinIO 深度适配

1. **执行环境切换至 shop313**：
   - Worker 与 Beat 运行环境由 Python 3.9 (/root/anaconda3/envs/shop/bin/python) 全面升级至 **Python 3.13.15 + Celery 5.6.3 + Django 6.0.8** (/root/anaconda3/envs/shop313/bin/python)。
   - deploy/systemd/shop-celery-worker.service 与 deploy/systemd/shop-celery-beat.service 已完成环境变量与启动命令更新。
   - 生产环境配置文件 /etc/shop/shop-celery.env 已开启 SHOP_USE_MINIO=1 与 AWS_QUERYSTRING_AUTH=0。

2. **系统服务与异步任务验收**：
   - 执行 systemctl daemon-reload && systemctl restart shop-celery-worker shop-celery-beat，两项服务均保持 ctive (running) 状态。
   - Worker 在线探测：celery inspect ping --destination=shop-worker@ziliao 返回 pong。
   - 异步任务执行验收：
     - generate_static_index.delay()：由 shop-worker@ziliao 消费成功，生成 77 个 MinIO 图片直链的 shop/static/index.html。
     - get_detail_html.delay(1)：由 shop-worker@ziliao 消费成功，生成 7 个 MinIO 图片直链的 shop/static/detail/1.html。
   - 解决了 Python 3.12+ 下由于短信 SDK 模块注释转义符引发的 SyntaxWarning。
