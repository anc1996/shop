# Shop 对象存储上传结构与混合兼容设计方案（RustFS 生产版）

> **说明**：本方案最初于过渡期基于 MinIO 编写；自 2026-12-02 迁移至 `192.168.20.5` 起，已全面切换至 **RustFS 1.0.4**（S3 兼容接口），不再使用 MinIO。代码中保留 `HybridMinIOStorage` 类名及 `MINIO_*` 环境变量名以确保零破坏兼容。

## 1. 混合智能存储层设计 (`shop/utils/storage.py`)

`HybridMinIOStorage` 继承自 `storages.backends.s3.S3Storage`，核心规则如下：
1. 清空全局 `self.location = ""`，统一由 `_normalize_name(name)` 执行幂等 Key 归一化（含 `..` 路径穿越拦截）：
   - 历史 FastDFS 键（`group1/M00/...`）→ 映射为 `media/legacy/group1/M00/...`
   - 已归一化的 `media/legacy/...` 或 `media/...` → 原样幂等返回
   - 新上传业务相对路径（如 `sku/xxx.jpg`、`brands/xxx.png`）→ 映射为 `media/<sub_dir>/...`
2. `url()` 方法默认开启 `USE_RELATIVE_MEDIA_URL=True`，统一返回 `/media/...` 同源相对路径，由 Nginx `:8049` 反向代理至 RustFS `http://127.0.0.1:9000/shop-media/media/`。

## 2. SPU 富文本图片防失效策略

- 严禁在 `tb_spu.desc_detail` 等富文本字段中写入带固定 IP/端口（如 `192.168.20.2:9000` 或 `:8888`）的绝对链接；
- 后台富文本上传接口（`SPUGoodsView.image`）与存量数据均统一使用 `/media/...` 相对路径，确保跨环境迁移零破图。
