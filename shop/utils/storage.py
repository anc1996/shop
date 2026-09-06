# -*- coding: utf-8 -*-
"""
Shop 项目智能混合对象存储后端 (Hybrid MinIO Storage)

功能职责：
1. 继承并扩展 storages.backends.s3.S3Storage；
2. 彻底清空全局固定 AWS_LOCATION，在底层重写 _normalize_name()；
3. 历史 FastDFS 存量文件（group1/ 开头）底层无感映射为 'media/legacy/group1/...'；
4. 新上传的标准业务文件（sku/、brands/、spu/、contents/ 等）规范映射为 'media/<sub_dir>/...'；
5. 全功能一致：save、open、exists、delete 与 url 均走同一套 S3 Key 幂等归一化；
6. 支持同源相对媒体路径（USE_RELATIVE_MEDIA_URL）与自定义公共访问基地址（MEDIA_PUBLIC_BASE_URL），
   兼顾 9081 开发端口直连、80 端口 Nginx 反向代理以及未来正式生产域名。
"""

import os
import re
from typing import Optional, Any
from django.conf import settings
from django.core.exceptions import SuspiciousOperation
from storages.backends.s3 import S3Storage, clean_name


class HybridMinIOStorage(S3Storage):
    """
    智能混合 MinIO 对象存储类
    """

    # 识别历史 FastDFS 卷名的正则（如 group1, group2 等）
    FASTDFS_GROUP_REGEX = re.compile(r"^group\d+/", re.IGNORECASE)

    def __init__(self, **settings_dict: Any) -> None:
        super().__init__(**settings_dict)
        # 强制清空父类 location，防止父类二次拼接前缀导致 media/media/... 冲突
        self.location = ""

    def _normalize_name(self, name: str) -> str:
        """
        S3 Key 底层核心幂等归一化函数。
        重写父类 _normalize_name，确保所有底层操作（_save、_open、exists、delete、url）
        均基于统一的 S3 Key 规则执行。

        :param name: 传入的文件逻辑相对路径
        :return: 对应的 MinIO 实际对象 Key
        :raises SuspiciousOperation: 当探测到路径穿越（..）或非法字符时抛出
        """
        if not name:
            return ""

        # 统一转为 POSIX 斜杠并去除首尾空白
        raw_name = str(name).strip().replace("\\", "/")

        # 基础安全检查：严防目录穿越攻击
        parts = [p for p in raw_name.split("/") if p]
        if ".." in parts:
            raise SuspiciousOperation(f"Attempted path traversal in storage key: '{name}' denied.")

        clean_path = "/".join(parts)

        # 1. 历史 FastDFS 存量资产路由
        # 样例 A：'group1/M00/00/02/CtM3BVrPB4GAWB72AAAw9e9094k647.jpg' -> 'media/legacy/group1/...'
        if self.FASTDFS_GROUP_REGEX.match(clean_path):
            return f"media/legacy/{clean_path}"

        # 样例 B：已经是归一化后的历史路径 'media/legacy/group1/...'（幂等保证）
        if clean_path.startswith("media/legacy/"):
            return clean_path

        # 2. 新业务标准生产资产路由
        # 样例 C：已经是归一化后的生产路径 'media/sku/xxx.jpg'（幂等保证）
        if clean_path.startswith("media/"):
            return clean_path

        # 样例 D：业务逻辑相对路径 'sku/xxx.jpg' -> 'media/sku/xxx.jpg'
        return f"media/{clean_path}"

    def url(
        self,
        name: str,
        parameters: Optional[dict] = None,
        expire: Optional[int] = None,
        http_method: Optional[str] = None,
    ) -> str:
        """
        生成资源的对外访问 URL。

        根据配置环境自适应生成：
        - 若开启 USE_RELATIVE_MEDIA_URL=True：返回同源相对路径（如 '/media/sku/xxx.jpg'）；
        - 若配置了 MEDIA_PUBLIC_BASE_URL：拼接该公共基准地址；
        - 默认模式：调用父类生成标准 MinIO 公开直链（http://192.168.20.2:9000/shop-media/...）。
        """
        if not name:
            return ""

        # 首先获取经过智能分流后的标准 S3 Key
        normalized_key = self._normalize_name(clean_name(name))

        # 模式一：开启同源相对路径（适配 Nginx 反向代理，彻底免疫 IP/域名/HTTPS 变动）
        use_relative = getattr(settings, "USE_RELATIVE_MEDIA_URL", False)
        if use_relative:
            return f"/{normalized_key}"

        # 模式二：显式配置了公共基地址（如 CDN 域名或自建网关）
        public_base = getattr(settings, "MEDIA_PUBLIC_BASE_URL", "").rstrip("/")
        if public_base:
            return f"{public_base}/{normalized_key}"

        # 模式三：回退至标准 S3/MinIO 生成逻辑（继承父类签名与端点拼接逻辑）
        return super().url(
            name=name,
            parameters=parameters,
            expire=expire,
            http_method=http_method,
        )
