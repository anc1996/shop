# WSL2测试环境搭建与FastDFS依赖清理迁移方案

## 1. 方案背景与架构演进目标

本项目基于 Django 框架开发，在前期迭代中已完成以下重要技术底座升级：
1. **Python 3.13 现代化升级**：全栈核心依赖已升级至 Python 3.13 与 Django 6 兼容技术栈；
2. **对象存储现代化**：通过 `shop.utils.storage.HybridMinIOStorage` 全面接入 MinIO 对象存储，已停用并禁用了 FastDFS 容器；
3. **认证双轨制与安全隔离**：实现了邮箱与多渠道短信自适应注册登录，并将所有数据库、缓存与第三方密钥抽离至 `.env.dev` 环境变量文件，杜绝源码敏感凭证泄露。

为了进一步提高开发迭代效率，规避多端网络延迟，并确立**“生产环境与开发测试环境严格物理隔离”**的铁律，现制定本方案，核心目标包含两部分：
- **物理拓扑重构**：将工作流平滑切换至“Windows 本地编辑（F盘） + WSL2 原生挂载测试（192.168.20.5） + 生产虚拟机集中数据源（192.168.20.2 保持只读）”三层架构；
- **彻底卸载 FastDFS 遗留依赖**：正式剥离全部 FastDFS 遗留代码与配置项，清理依赖清单，固化以 MinIO 为唯一默认对象存储的干净架构。

---

## 2. 三节点物理拓扑设计

```
┌─────────────────────────────────────────────────────────────┐
│ 节点 1: Windows 宿主机 (IP: 192.168.20.1)                    │
│ 工作目录: F:\openclaw\workspace\Django\shop                 │
│ 职能职责:                                                   │
│ 1. 核心代码与技术文档的编写来源 (PyCharm / IDE)              │
│ 2. 本地 Git 版本库托管与日常追踪 (git add / 提交门禁)        │
└───────────────────────────┬─────────────────────────────────┘
                            │ NTFS drvfs 原生挂载 (零延迟内存级共享)
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 节点 2: WSL2 测试虚拟机 (IP: 192.168.20.5, Debian 2代, root)  │
│ 挂载路径: /mnt/f/openclaw/workspace/Django/shop             │
│ Conda 环境: /root/anaconda3/envs/shop-test (Python 3.13)    │
│ 职能职责:                                                   │
│ 1. 单元测试与集成测试运行平台 (test_dual_track_auth 等)       │
│ 2. 开发服务器热启动 (0.0.0.0:9081 开发测试端口)             │
│ 3. Celery 异步任务与定时任务调试                             │
└───────────────────────────┬─────────────────────────────────┘
                            │ 内部网络通信 (跨机低延时直连，0.26ms)
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 节点 3: 生产虚拟机 (IP: 192.168.20.2, 主机名: ziliao, SSH: 22)│
│ 运行状态: 【完全只读 / 生产项目与配置 100% 保持不动】         │
│ 提供服务:                                                   │
│ - MySQL 主从数据库 (3306 端口)                              │
│ - Redis 缓存与 Celery 队列 (6379 端口)                       │
│ - MinIO 分布式对象存储 (9000/9001 端口)                     │
│ - Elasticsearch 8 全文检索引擎 (9200 端口)                   │
│ - Nginx + uWSGI 生产正式访问网关 (80/8049 端口)              │
└─────────────────────────────────────────────────────────────┘
```

### 拓扑优势分析
1. **零同步损耗**：Windows 编辑文件后，WSL2 通过 `/mnt/f/...` 实时感知文件变动，彻底告别 PyCharm SFTP 远程上传机制；
2. **极速测试闭环**：WSL2 具备完整的 Linux 原生环境和 Linux 内核网络栈，运行 Django 测试与 Celery Worker 性能远优于 Windows 原生环境；
3. **生产零风险**：生产机 `192.168.20.2` 不承载任何新功能的未验证代码，仅作为集中数据库与中间件服务器提供服务。

---

## 3. FastDFS 遗留依赖与代码深度清理方案

在上一阶段中，FastDFS 容器（`storage: b43bad39e488`, `tracker: 0be2804a2fd8`）已彻底停用且设置 `restart=no`，历史媒体数据已成功迁移至 MinIO `shop-media` 桶。现执行全链路代码清理：

### 3.1 配置层清理 (`shop/settings/dev_settings.py` & `product_setting.py`)

1. **废弃存储回退分支**：
   原配置中：
   ```python
   # 旧逻辑：若未开启 MinIO 则降级回退至 FastDFSStorage
   _FILE_STORAGE_BACKEND = (
       'shop.utils.storage.HybridMinIOStorage'
       if MINIO_ENABLED else
       'shop.utils.fastdfs.fdfs_storage.FastDFSStorage'
   )
   ```
   **重构方案**：彻底移除 `FastDFSStorage` 选项，永久固化为：
   ```python
   # 固化 MinIO 为唯一默认媒体存储后端
   _FILE_STORAGE_BACKEND = 'shop.utils.storage.HybridMinIOStorage'
   ```
2. **清理废弃常量与路径参数**：
   - 移除 `FDFS_CLIENT_CONF = os.path.join(BASE_DIR, 'utils/fastdfs/client.conf')`
   - 移除 `FDFS_BASE_URL = 'http://192.168.20.2:8888/'`
   - 移除 `FASTDFS_PATH = os.path.join(BASE_DIR, 'utils/fastdfs/client.conf')`

### 3.2 代码与文件层清理

| 目标绝对路径 (Windows) | 目标绝对路径 (Linux) | 说明与影响评估 |
| :--- | :--- | :--- |
| `shop/utils/fastdfs/client.conf` | `/home/source/Django/shop/shop/utils/fastdfs/client.conf` | FastDFS 客户端原生配置文件，已失效，直接删除 |
| `shop/utils/fastdfs/fdfs_storage.py` | `/home/source/Django/shop/shop/utils/fastdfs/fdfs_storage.py` | 基于 `fdfs_client` 的旧存储引擎类，业务已全部改用 MinIO，直接删除 |
| `shop/utils/fastdfs/__init__.py` | `/home/source/Django/shop/shop/utils/fastdfs/__init__.py` | 随目录一并删除 |
| `shop/utils/fastdfs/` | `/home/source/Django/shop/shop/utils/fastdfs/` | 清理整个子目录 |

### 3.3 依赖包层清理

- 检查并确保项目 `requirements.txt` 与 `requirements-py313.txt` 中**绝不包含** `fdfs-client-py` 等 C 扩展与老旧依赖；
- 新建的 WSL2 `shop-test` 环境在 pip 安装时将保持 100% 纯净，避免在 Python 3.13 编译老旧 C 扩展时产生报错。

---

## 4. WSL2 测试环境搭建与 Conda 复刻方案

### 4.1 环境参数与路径规划
- **WSL2 操作系统**：Debian GNU/Linux 13 (trixie/sid)
- **Anaconda 根目录**：`/root/anaconda3`
- **目标测试环境**：`/root/anaconda3/envs/shop-test`
- **Python 版本**：`Python 3.13`

### 4.2 环境创建与依赖对齐步骤

```bash
# 1. 在 WSL2 内部创建全新的独立隔离环境
/root/anaconda3/bin/conda create -n shop-test python=3.13 -y

# 2. 激活并升级基础构建工具
/root/anaconda3/envs/shop-test/bin/pip install --upgrade pip setuptools wheel

# 3. 基于生产对齐的 requirements-py313.txt 执行全量安装
/root/anaconda3/envs/shop-test/bin/pip install -r /mnt/f/openclaw/workspace/Django/shop/requirements-py313.txt
```

### 4.3 WSL2 专属网络与环境变量自适应 (`.env.dev`)

WSL2 (`192.168.20.5`) 与生产机 (`192.168.20.2`) 位于同一二层/三层网络内，网络延迟极低（实测 ping 为 0.26ms）。在 `F:\openclaw\workspace\Django\shop\shop\settings\.env.dev` 中，配置连接生产虚拟机的中间件服务：

```ini
# MySQL 生产主库连接配置 (从 WSL2 访问生产机 192.168.20.2)
SHOP_DB_HOST=192.168.20.2
SHOP_DB_PORT=3306
SHOP_DB_USER=shop
SHOP_DB_PASSWORD=123456
SHOP_DB_NAME=shop

# MySQL 生产从库连接配置
SHOP_DB_SLAVE_HOST=192.168.20.2
SHOP_DB_SLAVE_PORT=3306
SHOP_DB_SLAVE_USER=root
SHOP_DB_SLAVE_PASSWORD=123456
SHOP_DB_SLAVE_NAME=shop

# Redis 缓存与 Celery Broker
SHOP_REDIS_HOST=192.168.20.2
SHOP_REDIS_PORT=6379
SHOP_REDIS_PASSWORD=123456

# MinIO 对象存储测试配置
SHOP_USE_MINIO=1
MINIO_ENDPOINT=http://192.168.20.2:9000
MINIO_BUCKET=shop-media
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=12345678

# Elasticsearch 7/8 全文检索
HAYSTACK_URL=http://192.168.20.2:9200/
```

---

## 5. 项目代码迁移实施规划 (`E:` -> `F:`)

1. **目录结构创建**：
   - 目标路径为 `F:\openclaw\workspace\Django\shop`；
2. **完整镜像复制**：
   - 使用文件系统递归复制工具，将 `E:\source\python\python_Web_Development\demo\shop` 整体复制至 `F:\openclaw\workspace\Django\shop`；
   - 包含 `.git/`、`说明书/`、`shop/`、`celery_tasks/`、`script/`、`manage.py`、`.gitignore` 及相关配置文件；
3. **权限与换行符保障**：
   - WSL2 挂载 NTFS 时默认采用 `0777` 读写掩码，确保 `root` 用户具备完整执行、编译与写入权限；
   - 保证 `.sh` 脚本在 Linux 下保持 LF 换行符。

---

## 6. 验证与验收标准

完成迁移与环境构建后，在 WSL2 内部通过以下四级测试矩阵验收：

1. **第一级：Django 系统自检**
   ```bash
   cd /mnt/f/openclaw/workspace/Django/shop
   /root/anaconda3/envs/shop-test/bin/python manage.py check
   ```
   **验收标准**：输出 `System check identified no issues (0 silenced)`，无任何 FastDFS import 错误。

2. **第二级：中间件连通性测试**
   ```bash
   /root/anaconda3/envs/shop-test/bin/python -c "
   import MySQLdb, redis, boto3
   db = MySQLdb.connect(host='192.168.20.2', user='shop', passwd='123456', db='shop', port=3306)
   print('MySQL OK:', db.get_server_info())
   r = redis.Redis(host='192.168.20.2', port=6379, password='123456')
   print('Redis OK:', r.ping())
   s3 = boto3.client('s3', endpoint_url='http://192.168.20.2:9000', aws_access_key_id='admin', aws_secret_access_key='12345678')
   print('MinIO OK:', [b['Name'] for b in s3.list_buckets()['Buckets']])
   "
   ```
   **验收标准**：MySQL、Redis、MinIO 均成功握手返回数据。

3. **第三级：全量双轨认证业务单测**
   ```bash
   /root/anaconda3/envs/shop-test/bin/python script/test_dual_track_auth.py
   ```
   **验收标准**：全部 7 项测试通过率 100%（SMSGateway、EmailCodeView、纯邮箱用户注册、邮箱登录、手机号注册登录、用户名登录、EmailCountView）。

4. **第四级：开发服务端口验证**
   ```bash
   /root/anaconda3/envs/shop-test/bin/python manage.py runserver 0.0.0.0:9081
   ```
   **验收标准**：宿主机访问 `http://192.168.20.5:9081/` 与 `http://192.168.20.1:9081/` 首页 200 OK，静态资源与 MinIO 媒体图片展示正常。

---

## 7. 生产安全隔离与零风险回滚策略

- **生产只读承诺**：生产虚拟机 `192.168.20.2` 在整个迁移与测试环境构建过程中不作任何代码或配置文件修改；
- **旧工作区完整保留**：原 `E:\source\python\python_Web_Development\demo\shop` 目录完整保留，不执行硬删除；若在 F 盘测试过程中发现任何非预期问题，可随时无缝切换回原工作区；
- **Git 提交门禁**：所有变动严格经过用户验收批准后，方可在主干执行 `git commit`。
