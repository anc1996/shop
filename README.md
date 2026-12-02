# Shop 电商平台（Django 6.1 + DRF 3.18 + Python 3.13 现代化版本）

## 项目概述

Shop 是一个前后端结合的 B2C 电商平台，包含：
- **商城前台**（Django 6.1 + Jinja2 + 静态化加速）：首页广告频道、商品列表与详情、Elasticsearch 9 中文全文检索、图形/邮箱/多渠道短信双轨认证、省市区三级联动、购物车、订单与支付、用户中心。
- **后台管理 API**（Django REST Framework 3.18 + OpenAPI 3.0）：JWT 鉴权、数据统计、用户与 RBAC 权限管理、SKU/SPU/品牌/规格/频道/图片管理、订单状态管理，配合独立 Vue 管理端 `shop_admin`（`:8050`）。
- **智能 Agent 模块**（`shop/apps/agent`）：提供工具清单与对话式商品查询能力。

---

## 当前生产技术栈（2026-12 现代化基线）

| 组件 / 层级 | 技术选型与版本 | 说明 |
| :--- | :--- | :--- |
| **Python** | `3.13.18`（Conda `shop313`） | 3.13 系列最新稳定版 |
| **Web 框架** | `Django 6.1.3` | 启用 Django 6 `STORAGES` 与 Django 6.1 `MAILERS` 规范 |
| **REST API** | `Django REST Framework 3.18.3` + `django-filter 26.2` | 完整 RESTful 后台接口 |
| **OpenAPI 文档** | `drf-spectacular 0.30.0`（OpenAPI 3.0） | 已彻底移除废弃的 `drf-yasg` / `coreapi` |
| **主数据库** | `PostgreSQL 18.7` + `psycopg[binary] 3.3.9` | 替代旧版 MySQL / PyMySQL |
| **缓存与队列** | `Redis 8.12` + `django-redis 7.0.0` + `Celery 5.7.0` | 分库缓存、Session、验证码、静态页异步刷新 |
| **对象存储** | `RustFS 1.0.4`（S3 兼容）+ `django-storages 1.14.6` + `boto3 1.44.17` | `HybridMinIOStorage` 兼容历史与新上传路径，已淘汰 FastDFS / MinIO |
| **全文检索** | `Elasticsearch 9.5.7`（HTTPS + IK 中文分词）+ `django-haystack 3.4.0` + `elasticsearch 9.5.1` | 通过自定义 `shop.utils.haystack_es9.Elasticsearch9SearchEngine` 驱动 |
| **图片与模板** | `Pillow 13.0.0` + `Jinja2 3.1.6` | 适配 Pillow 10~13 `textbbox` 图形验证码 |
| **应用部署** | `uWSGI 2.0.31` + `Nginx 1.30.8` + `systemd` | 商城 `:8049` / Vue 后台 `:8050` |

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements-py313.txt
```

### 2. 配置环境变量

严禁将任何真实密钥提交到 Git 仓库。请复制模板并填写真实本地凭据（`.env*` 已被 `.gitignore` 忽略）：

```bash
cp shop/settings/.env.example shop/settings/.env.dev
```

### 3. 系统自检与运行

```bash
# 零警告系统检查与 OpenAPI Schema 校验
python -Wd manage.py check
python -Wd manage.py spectacular --validate --file /tmp/schema.yml

# 收集静态文件与重建 ES9 索引
python manage.py collectstatic --noinput
python manage.py rebuild_index --noinput

# 启动开发服务器
python manage.py runserver 0.0.0.0:8049
```

---

## 核心路由与文档入口

- 商城前台：`http://192.168.20.5:8049/`
- 后台管理 Vue 面板：`http://192.168.20.5:8050/`
- Django Admin：`http://192.168.20.5:8049/admin/`
- OpenAPI 3.0 Schema：`http://192.168.20.5:8049/shop_admin/schema/`
- Swagger UI：`http://192.168.20.5:8049/shop_admin/swagger/`（与 `/shop_admin/schema/swagger-ui/` 等价）
- ReDoc：`http://192.168.20.5:8049/shop_admin/swagger-docs/`（与 `/shop_admin/schema/redoc/` 等价）

---

## 模块与说明书索引

### 业务子应用（`shop/apps/`）
- `contents`（首页频道广告与静态化）、`users`（用户与双轨注册认证）、`verifications`（图形/邮箱/多渠道短信验证码）、`oauth`（第三方登录）、`areas`（省市区三级联动）、`goods`（商品与 ES9 检索）、`carts`（购物车）、`orders`（订单）、`payment`（支付）、`shop_admin`（后台 DRF 管理接口）、`agent`（智能 Agent 接口）。

### 关键运维与演进说明书（`说明书/`）
- [20.5 生产迁移与 Python 3.13 / Django 6.1 / DRF 3.18 现代化升级说明](./说明书/20.5生产迁移与Python3.13_Django6.1_DRF3.18现代化升级说明.md)
- [邮箱与多渠道手机验证码双轨认证架构设计方案](./说明书/邮箱与多渠道手机验证码双轨认证架构设计方案.md)
- [对象存储上传结构与混合兼容设计方案（RustFS 生产版）](./说明书/MinIO对象存储上传结构与混合兼容设计方案.md)
- [Celery 部署方案](./说明书/Celery部署方案.md)
- [Agent 能力设计与实现方案](./说明书/Agent能力设计与实现方案.md)
- [开发细节规范](./说明书/开发细节规范.md)
