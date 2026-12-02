# WSL2 同源运行环境与 FastDFS 依赖清理方案（2026-12 最新状态）

## 1. 当前同源运行架构

本项目已不再使用旧版 `192.168.20.2` 或独立的 `/home/source/Django/shop` 同步副本，而是统一采用 **Windows 编辑 + WSL2 直接运行** 同源模式：
- **Windows 编辑路径**：`F:\openclaw\workspace\Django\shop`
- **WSL2 运行路径（`192.168.20.5`）**：`/mnt/f/openclaw/workspace/Django/shop`
- **Conda 环境**：`/root/anaconda3/envs/shop313`（`Python 3.13.18` + `Django 6.1.3` + `DRF 3.18.3`）

## 2. 基础设施与清理成果

- **FastDFS 与 MinIO**：代码中 `shop/utils/fastdfs/` 与所有 FDFS 引用已清理；MinIO 容器与镜像已全部卸载删除，统一由原生 **RustFS 1.0.4** 承载。
- **MySQL → PostgreSQL 18.7**：已切换为 `django.db.backends.postgresql` + `psycopg[binary] 3.3.9`，移除 `PyMySQL`。
- **uWSGI Socket**：因 `/mnt/f` 为 9p/drvfs 挂载，`uwsgi.ini` 将 `socket` 与 `pidfile` 置于 `/run/shop/`（由 systemd `RuntimeDirectory=shop` 自动创建），Nginx `html_shop.web.conf` 通过 `unix:/run/shop/shop.sock` 通信。
