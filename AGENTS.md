# Shop Agent Instructions

## 工作环境与同步规则（2026-12 生产基线）

- **生产运行环境（WSL2 Debian 13）**：`192.168.20.5:/mnt/f/openclaw/workspace/Django/shop`（Conda 环境 `/root/anaconda3/envs/shop313`，`Python 3.13.18` + `Django 6.1.3` + `DRF 3.18.3`）；旧生产机 `192.168.20.2` 上的 `shop` 服务已下线并清理。
- **配套 Vue 后台前端**：`192.168.20.5:/home/source/vue/shop_admin`（Nginx `:8050`，请求后端 `http://192.168.20.5:8049/shop_admin`）。
- **Windows 本地工作区**：同步镜像于 `E:/source/python/python_Web_Development/demo/shop` 与 `F:/openclaw/workspace/Django/shop`。任何一端变更后须保持双端同步，严禁跨端覆盖。
- **Git 提交与安全门禁**：
  - 严禁将 `.env*`、数据库密码、第三方邮箱授权码、短信/OAuth 密钥、`nginx_static/`、`shop/static/detail/`、`logs/` 提交至 Git 仓库；
  - 修改完成后须运行 `python -Wd manage.py check` 与 `python -Wd manage.py spectacular --validate` 验证零警告，并完成线上核心接口验收后再经用户确认提交/推送。

## 架构基线与业务接口契约保护铁律

1. **配置分层**：统一由 `shop/settings/base.py` 承载公共配置，`dev_settings.py` 与 `product_setting.py` 继承覆盖，保持既有 `DJANGO_SETTINGS_MODULE` 导入路径 100% 兼容。
2. **数据库**：使用原生 **PostgreSQL 18.7**（`psycopg[binary] >= 3.3.9`），不再依赖 MySQL / PyMySQL。
3. **对象存储**：统一使用 **RustFS**（S3 兼容接口，`shop-media` 桶，Nginx `/media/` 反代，`HybridMinIOStorage`），彻底下线 FastDFS 与旧 MinIO 容器。
4. **全文检索**：复用 20.5 原生容器 `wagtailblog3-es9`（**Elasticsearch 9.5.7 + IK 分词**，独立 `shop` 索引，HTTPS + CA 证书），由自定义 `shop.utils.haystack_es9.Elasticsearch9SearchEngine` 驱动；**禁止单独停删 `wagtailblog3-es9`**。
5. **OpenAPI 文档**：统一使用 **`drf-spectacular`**（OpenAPI 3.0），已彻底移除 `drf-yasg` 与 `coreapi`，通过 `JSONWebTokenAuthenticationScheme` 自动注册认证并保持 `/shop_admin/swagger/` 等历史路径兼容。
6. **Django 6.1 规范**：统一使用 `STORAGES` 与 `MAILERS` 字典配置，不再使用废弃的 `DEFAULT_FILE_STORAGE` / `STATICFILES_STORAGE` / 顶层 `EMAIL_BACKEND` 等配置项。
7. **JWT 与接口契约**：严禁擅自改动既有前后端路由、入参/出参结构；`shop.utils.jwt_auth` 继续同时兼容 `Authorization: JWT <token>` 与 `Authorization: Bearer <token>`，登录返回 `{token, id, username}`。
