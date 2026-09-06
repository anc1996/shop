# Shop 项目 MinIO 对象存储上传结构与混合兼容设计方案

## 1. 方案背景与演进目标

### 1.1 现状基线与已有成果
在上一阶段的升级工作中，系统已成功停用老旧的 FastDFS 容器，并在远端（`192.168.20.2:9000`）上线了 MinIO 对象存储服务（Bucket: `shop-media`，策略: `download` 公开读）。
- MySQL 数据库中存量的 136 条历史媒体数据及富文本内容已全量同步至 MinIO 桶的 `media/legacy/` 前缀下。
- 系统已将默认存储后端切换为 `storages.backends.s3.S3Storage`，并通过配置 `AWS_LOCATION = 'media/legacy'` 实现了历史存量图片的正常访问与零感知兼容。

### 1.2 核心痛点与风险审计
经架构审查与真实环境测试，当前存储结构在处理**新上传图片**时暴露出以下 5 大结构性痛点：
1. **资产分类混淆与 legacy 前缀过度保持**：当前新上传的生产商品图片，被全局的 `AWS_LOCATION` 强制打包存入了 MinIO 桶的 `media/legacy/` 目录下（如 `media/legacy/sku/...`）。新资产混在遗留废弃数据目录下，严重违背对象存储生命周期管理规范。
2. **数据库路径格式“双轨分裂”**：老数据在 MySQL 中记录为 `group1/M00/00/02/...`，新上传数据记录为 `sku/<uuid>.jpg`。若后续第三方脚本或数据清洗逻辑假定路径格式固定，极易引发异常。
3. **SPU 富文本图片硬编码绝对 URL 风险**：富文本编辑器上传接口直接返回完整绝对地址（如 `http://192.168.20.2:9000/shop-media/media/legacy/spu/<uuid>.jpg`），并硬编码存入 `tb_spu.desc_detail`。未来一旦服务器 IP 调整、域名切换、启用 CDN 或全站升级 HTTPS，富文本中的图片将全部变为死链。
4. **原生 Django Admin 上传缺失防重名与目录规范**：`goods/models.py` 与 `contents/models.py` 中的 `ImageField` 均未定义 `upload_to`。一旦脱离特定的 Vue API 后台直接在 Django 原生后台上传，原始文件名将直接上传至根目录，存在同名覆盖和中文乱码风险。
5. **静态化页面缓存刷新脱节**：目前仅有修改 SKU 图片时会触发 Celery 异步更新静态详情页（`detail/{sku_id}.html`），而 SPU 描述修改或品牌 Logo 变更均未联动刷新，导致前端静态页“保持陈旧”。

### 1.3 核心设计目标
- **物理资产解耦**：新上传的图片资产脱离 `media/legacy` 目录，归入规范的生产命名空间（如 `media/sku/`、`media/brands/`）。
- **向后 100% 兼容**：对存量 136 条历史数据与老接口出入参保持 0 破坏，无需全量修改历史数据库。
- **富文本相对同源化**：通过 Nginx 反向代理将媒体访问相对同源化，消除 IP/域名变更带来的死链隐患。
- **模型层规范统一**：在 Model 级别补齐自动 UUID 与动态目录生成器，让 API 与原生后台享受同等保护。
- **静态化联动闭环**：完善 Celery 异步刷新机制，彻底解决缓存陈旧问题。

---

## 2. 混合智能存储层设计 (Hybrid Storage Architecture)

### 2.1 架构思路与核心组件
不再使用单一写死 `AWS_LOCATION = 'media/legacy'` 的通用 S3Storage，而是在 `shop/utils/storage.py` 中实现继承自 `storages.backends.s3.S3Storage` 的定制存储类：`HybridMinIOStorage`。

```
                       Django ORM / default_storage.url(name)
                                         │
                                         ▼
                     ┌───────────────────────────────────────┐
                     │         HybridMinIOStorage            │
                     │  - 继承自 storages.backends.s3.S3Storage │
                     └───────────────────┬───────────────────┘
                                         │ 路径智能探测
                     ┌───────────────────┴───────────────────┐
                     │                                       │
                     ▼ 是                                    ▼ 否
           [name 以 group1/ 开头?]                   [属于标准业务相对路径?]
                     │                                       │
                     ▼                                       ▼
       [映射至历史兼容前缀]                    [映射至标准规范前缀]
       Key: media/legacy/group1/...           Key: media/sku/... 或 media/brands/...
```

### 2.2 核心代码设计方案 (`shop/utils/storage.py`)

```python
# -*- coding: utf-8 -*-
from urllib.parse import urljoin
from storages.backends.s3 import S3Storage


class HybridMinIOStorage(S3Storage):
    """
    智能混合对象存储后端：
    1. 针对历史 FastDFS 存量文件（以 group1/ 开头），自动路由至 'media/legacy/' 目录；
    2. 针对新上传的标准业务文件（如 sku/、brands/、spu/、users/），直接写入并解析至 'media/' 标准生产前缀；
    3. 屏蔽底层路径差异，对外统一生成干净、规范且永不失效的访问链接。
    """

    def _clean_name(self, name):
        name = super()._clean_name(name)
        # 若是老数据且未带前缀，重定向其底层 S3 Key
        return name

    def get_object_parameters(self, name):
        params = super().get_object_parameters(name)
        # 设置全局不可变缓存或公共读属性
        return params

    def url(self, name, parameters=None, expire=None, http_method=None):
        """
        重写 URL 生成逻辑：
        - group1/ 开头 -> http://192.168.20.2:9000/shop-media/media/legacy/group1/...
        - 新业务路径 -> http://192.168.20.2:9000/shop-media/media/sku/...
        """
        if not name:
            return ""

        clean_name = str(name).lstrip("/")
        endpoint = self.endpoint_url.rstrip("/")
        bucket = self.bucket_name

        if clean_name.startswith("group1/"):
            # 历史遗留资产
            return f"{endpoint}/{bucket}/media/legacy/{clean_name}"
        else:
            # 新生产资产
            if clean_name.startswith("media/"):
                return f"{endpoint}/{bucket}/{clean_name}"
            return f"{endpoint}/{bucket}/media/{clean_name}"
```

### 2.3 存储配置变更 (`shop/settings/dev_settings.py`)
```python
# 启用智能混合存储类
_FILE_STORAGE_BACKEND = 'shop.utils.storage.HybridMinIOStorage'

STORAGES = {
    'default': {'BACKEND': _FILE_STORAGE_BACKEND},
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}
DEFAULT_FILE_STORAGE = _FILE_STORAGE_BACKEND
```

---

## 3. SPU 富文本图片防失效方案 (Anti-Broken URL Strategy)

### 3.1 核心问题定位
[SpusViewSet.py](</E:/source/python/python_Web_Development/demo/shop/shop/apps/shop_admin/views/SpusViewSet.py:103>) 当前在 `image()` 方法中直接返回 `default_storage.url(image_url)`，该方法返回了携带主机 IP `192.168.20.2:9000` 的完整物理绝对地址，导致编辑器存入死链。

### 3.2 架构解决策略：Nginx 媒体统一反代与同源相对路径化

#### 步骤一：在 Nginx 宿主机配置反向代理映射
通过 Nginx（端口 80）暴露统一的同源媒体路径 `/media/`，代理至 MinIO 服务的存储桶路径：
```nginx
# /etc/nginx/sites-available/shop 或 nginx.conf
server {
    listen 80;
    server_name 192.168.20.2 ov-vo.cn localhost;

    # 媒体文件反向代理至 MinIO shop-media 存储桶
    location /media/ {
        proxy_pass http://127.0.0.1:9000/shop-media/media/;
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 开启静态缓存，减轻 MinIO 压力
        proxy_cache_valid 200 302 7d;
        proxy_cache_valid 404 1m;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }

    # 其余原由 Nginx 代理的前端与接口保持原样
}
```

#### 步骤二：改造富文本图片上传视图的出参逻辑
在 `SpusViewSet.py` 中，支持通过配置判断：优先返回同源相对路径 `/media/spu/<uuid>.jpg`：
```python
def image(self, request):
    data = request.data.get('image')
    if data is None:
        return Response(status=HTTP_400_BAD_REQUEST)
    try:
        image_name = save_upload(data, 'spu')
    except Exception:
        raise serializers.ValidationError({'error': 'Upload failed.'})

    # 若开启了同源反代模式，返回相对 URL，彻底免疫 IP/域名/HTTPS 变动
    if getattr(settings, 'USE_RELATIVE_MEDIA_URL', True):
        clean_key = image_name.lstrip('/')
        relative_url = f"/media/{clean_key}"
        return Response({'img_url': relative_url}, status=HTTP_201_CREATED)

    return Response({'img_url': default_storage.url(image_name)}, status=HTTP_201_CREATED)
```

**优势收益**：
- 富文本 HTML 中存储的格式统一为 `<img src="/media/spu/abc.jpg" />`。
- 无论是本地测试、局域网访问、还是未来上线正式域名 `https://www.myshop.com`，浏览器均按当前访问域名自动加载，**永远不会失效，不需要二次批量洗数据**。

---

## 4. 模型层与视图层标准化改造 (Model-Level Standardization)

### 4.1 核心问题
目前 `goods/models.py` 的各个 `ImageField` 缺乏 `upload_to` 约束，直接在 Django Admin 或调用 `model.image.save()` 时会导致文件名散乱在根目录。

### 4.2 统一动态路径生成器设计 (`shop/utils/upload_utils.py`)
```python
# -*- coding: utf-8 -*-
import os
from uuid import uuid4
from django.utils.deconstruct import deconstructible


@deconstructible
class GenerateUploadPath:
    """
    可序列化的动态上传路径生成器，适配 Django 迁移机制
    """
    def __init__(self, sub_dir):
        self.sub_dir = sub_dir.strip("/")

    def __call__(self, instance, filename):
        ext = os.path.splitext(filename)[1].lower()
        if not ext:
            ext = ".jpg"
        new_filename = f"{uuid4().hex}{ext}"
        return f"{self.sub_dir}/{new_filename}"


sku_image_upload_to = GenerateUploadPath("sku")
brand_logo_upload_to = GenerateUploadPath("brands")
spu_image_upload_to = GenerateUploadPath("spu")
content_image_upload_to = GenerateUploadPath("contents")
```

### 4.3 模型字段改造
在 `goods/models.py` 与 `contents/models.py` 中引入并绑定：
- `SKUImage.image = models.ImageField(upload_to=sku_image_upload_to, verbose_name='图片')`
- `Brand.logo = models.ImageField(upload_to=brand_logo_upload_to, verbose_name='Logo图片')`
- `Content.image = models.ImageField(upload_to=content_image_upload_to, null=True, blank=True, verbose_name='图片')`

这样，即使后续增加新的后台管理功能或使用 Django 原生后台，系统也能在底层 ORM 强制保证图片路径归一化，杜绝重名冲突与字符编码问题。

---

## 5. 缓存与静态化页面联动机制 (Static Page Invalidation)

### 5.1 痛点闭环
商品静态页由 Nginx 直接托管在磁盘上，若仅修改了商品相关的其他属性（SPU 描述、品牌 Logo），静态 HTML 中的图片将无法更新。

### 5.2 联动事件总线设计
在涉及图片与描述更新的序列化器或视图中，完善异步派发调用：
1. **SKU 图片变动 (`image_serializer.py`)**：已实现 `get_detail_html.delay(sku_id=image.sku_id)`；
2. **品牌变动 (`brand_serializer.py`)**：Logo 更新后，异步派发 `generate_static_index.delay()` 刷新包含品牌展示的静态首页；
3. **SPU 描述变动 (`SpusViewSet.py`)**：SPU 详情更新后，遍历查询该 SPU 下的所有 SKU，批量派发：
   ```python
   for sku in instance.sku_set.all():
       get_detail_html.delay(sku_id=sku.id)
   ```

---

## 6. 分阶段实施路线、审批门禁与回滚预案

严格遵循“单功能单 Commit、启动端口实测、用户审批后提交”的研发纪律，将方案拆分为 4 个可独立验证的里程碑：

### 阶段一：实现 `HybridMinIOStorage` 并验证双轨兼容（核心底层）
- [ ] 编写 `shop/utils/storage.py` 并配置至 `dev_settings.py`。
- [ ] 在 9081 端口回归：验证首页历史 77 张 MinIO 图片读取正常。
- [ ] 编写测试脚本：上传一张新图片，验证写入路径为 `media/sku/...` 而非 `media/legacy/sku/...`。
- [ ] 启动 9081 端口供用户实测，经批准后执行 Git 提交。

### 阶段二：实现富文本图片防失效与 Nginx 媒体反代配置
- [ ] 在 Nginx 中配置 `/media/` 代理至 MinIO `shop-media` 桶。
- [ ] 修改 `SpusViewSet.image` 上传返回逻辑，输出同源相对路径。
- [ ] 测试富文本图片在新建、保存、回显与跨域名访问时的稳定性。
- [ ] 启动 9081 端口供用户实测，经批准后执行 Git 提交。

### 阶段三：模型层补充 `upload_to` 路径生成器
- [ ] 编写 `shop/utils/upload_utils.py`。
- [ ] 改造 `SKUImage`、`Brand`、`Content` 模型字段，执行 `makemigrations` 与 `migrate`。
- [ ] 启动 9081 端口供用户实测，经批准后执行 Git 提交。

### 阶段四：完善 Celery 静态页异步刷新链路
- [ ] 在 `BrandSerializer` 与 `SpusViewSet` 中接入 `get_detail_html` 与 `generate_static_index` 异步联动。
- [ ] 实测修改 SPU / 品牌后，磁盘 HTML 文件即时刷新。
- [ ] 启动 9081 端口供用户实测，经批准后执行 Git 提交。

### 6.2 应急回滚预案
- 若在任意阶段发现图片解析异常或前端不兼容，只需在 `dev_settings.py` 中将 `_FILE_STORAGE_BACKEND` 切换回标准的 `storages.backends.s3.S3Storage` 并还原 `AWS_LOCATION = 'media/legacy'`，系统即可 100% 立即回滚到当前稳定基线，数据零风险。

---

## 7. 架构复核后的必要优化（实施前必须采纳）

本节是对前述草案的二次技术复核。原方案的总体方向可行，但直接照搬示例代码会产生路径重复、9081 媒体 404 和误删历史文件等问题。因此，阶段一实施前必须落实以下修订。

### 7.1 `url()` 单独重写不够，必须统一 S3 Key 归一化

`django-storages==1.14.6` 的 `S3Storage` 在 `save()`、`open()`、`delete()`、`exists()` 和 `url()` 内部都会经过名称归一化。仅重写 `url()` 只能改变返回链接，不能改变实际写入、读取和删除的对象 Key；新文件仍可能写入 `media/legacy/sku/...`，历史文件的 `open()`/`exists()` 也可能被解析到错误位置。

实现时必须让所有操作共用一个幂等的 `_normalize_name()`（或等价的内部 `_storage_key()`）路由函数：

| 数据库中的逻辑名称 | MinIO 实际 Key |
| --- | --- |
| `group1/M00/...` | `media/legacy/group1/M00/...` |
| `media/legacy/group1/M00/...` | `media/legacy/group1/M00/...`（幂等） |
| `sku/<uuid>.jpg` | `media/sku/<uuid>.jpg` |
| `media/sku/<uuid>.jpg` | `media/sku/<uuid>.jpg`（幂等） |

实现要点：

1. 关闭父类的全局遗留前缀：Hybrid 存储启用时将 `AWS_LOCATION` 设为空字符串；否则父类仍可能再次拼接 `media/legacy`。
2. `_normalize_name()` 必须拒绝绝对路径、空路径和包含 `..` 的路径，避免对象路径穿越。
3. 对 `media/`、`media/legacy/`、`group1/` 前缀分别处理，保证重复调用不会产生 `media/media/...` 或 `media/legacy/media/legacy/...`。
4. `url()` 应基于归一化后的 Key 生成链接，不能再次手工拼接业务前缀；否则会出现 URL 与 `open/delete` 不一致。
5. 为历史路径增加单元测试：`save -> exists -> open -> url -> delete` 全链路均使用同一个 Key。删除操作必须只删除逻辑名称对应的对象，禁止对 `group1/` 做模糊前缀删除。

### 7.2 MinIO 访问 URL 必须区分“对象 API 地址”和“同源媒体地址”

草案中的 `/media/...` 相对地址只有在请求经过 Nginx `80` 端口且 Nginx 已配置 `location /media/` 时才成立。用户直接访问 `http://192.168.20.2:9081/` 时，相对地址会回到 Django 开发服务器；如果没有 Django 媒体路由，就会得到 404。

因此需要增加显式配置并按环境选择：

```python
# 经过 Nginx 访问时使用同源路径；9081 直连测试时可设置为
# http://192.168.20.2/media 或 MinIO 的公开对象前缀。
MEDIA_PUBLIC_BASE_URL = os.getenv("MEDIA_PUBLIC_BASE_URL", "")
USE_RELATIVE_MEDIA_URL = os.getenv("USE_RELATIVE_MEDIA_URL", "0").lower() in {
    "1", "true", "yes", "on",
}
```

- Nginx 入口（80）且 `USE_RELATIVE_MEDIA_URL=1`：返回 `/media/spu/<uuid>.jpg`。
- 9081 直连测试：返回 `MEDIA_PUBLIC_BASE_URL + /spu/<uuid>.jpg`，或先通过 Nginx 入口测试，不得假定 9081 自动代理媒体。
- 生产环境：使用域名级 `MEDIA_PUBLIC_BASE_URL`，禁止把 `192.168.20.2:9000` 写死进业务数据。

Nginx 反代应验证 `proxy_pass` 的 URI 拼接结果、缓存头、Range 请求和 404 行为；若 MinIO 桶改为私有，必须改用后端签发短期预签名 URL，不能继续返回公开直链。

### 7.3 `upload_to` 改造范围应覆盖实际图片字段

草案列出了 `Brand.logo`、`SKUImage.image` 和 `Content.image`，但 `SKU.default_image` 也是 `ImageField`，应一并绑定 `sku_image_upload_to`（或单独的 `sku/default` 生成器）。否则 Django Admin 仍会把默认图写入根目录。

`save_upload()` 目前显式生成 `brands/<uuid>`、`spu/<uuid>` 等名称，因此不会自动调用 Model 的 `upload_to`；两套路径规则必须保持一致，建议抽取为同一组上传路径工具，避免 API 与 Admin 规则漂移。新增 `upload_to` 属于模型状态变更，应生成并检查迁移文件；通常不会改动数据库列，但必须执行 `makemigrations --check --dry-run` 验证。

### 7.4 静态页刷新必须绑定事务提交，并覆盖所有入口

仅在 DRF Serializer 中派发任务无法覆盖 Django Admin 或其它 ORM 写入。派发应放在 `transaction.on_commit()` 中，避免事务回滚后生成错误页面：

- SKU 图片/字段变化：刷新对应 SKU 详情页；
- SPU 描述变化：查询该 SPU 下 SKU，批量刷新详情页；
- 品牌 Logo 或名称变化：查询该品牌关联 SKU，刷新受影响详情页，并按实际页面依赖刷新首页。

任务需要具备幂等性、失败重试和队列限流；大批量品牌更新不得在请求线程内逐条同步生成 HTML，也不得制造未提交事务可见的数据。

### 7.5 迁移、回滚与验收门禁补充

在切换默认存储后，必须先执行只读盘点，再进行任何删除：

1. 统计数据库中的空值、FastDFS URL、`group1/`、`media/legacy/` 和标准 `media/` 路径数量；
2. 对每条引用执行 MinIO `head_object` 验证，记录缺失清单；
3. 先双读验证，再启用新写入；至少保留一个可回退窗口，不删除 `media/legacy/`；
4. 验收 `manage.py check`、存储全链路测试、富文本回显测试、9081 与 Nginx 两种入口测试；
5. 用户在 9081 完成测试并明确批准前，只允许 `git add` 暂存，不执行 `git commit`。

**复核结论：**总体架构“混合存储 + 同源媒体 + 动态上传路径 + 异步失效”可以保留；但必须先按本节修订存储 Key 归一化、9081 媒体访问策略、图片字段覆盖范围和事务提交时机，修订完成后再进入阶段一编码。
