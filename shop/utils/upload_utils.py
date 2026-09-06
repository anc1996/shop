# -*- coding: utf-8 -*-
"""
Shop 项目统一文件上传路径生成器 (Upload Path Utilities)

功能职责：
1. 提供可反解 (@deconstructible) 的动态上传路径生成器，完美适配 Django 迁移；
2. 规范化文件名：自动小写化后缀，统一使用 UUID4 规避重名冲突与中文乱码；
3. 统一 DRF API 上传与 Django 原生后台/ORM 上传的目录结构（sku/、brands/、spu/、contents/）；
4. 杜绝路径穿越与非安全字符。
"""

import os
from uuid import uuid4
from typing import Optional, Any
from django.utils.deconstruct import deconstructible


def sanitize_extension(filename: str, default_ext: str = ".jpg") -> str:
    """
    提取并净化文件扩展名，统一转为小写。
    """
    if not filename:
        return default_ext
    base_name = os.path.basename(str(filename).replace("\\", "/"))
    ext = os.path.splitext(base_name)[1].lower()
    return ext if ext else default_ext


def build_unique_filename(sub_dir: str, original_filename: str, default_ext: str = ".jpg") -> str:
    """
    生成标准化的业务相对路径：{sub_dir}/{uuid4}{ext}
    """
    clean_sub_dir = sub_dir.strip("/")
    ext = sanitize_extension(original_filename, default_ext)
    unique_name = f"{uuid4().hex}{ext}"
    return f"{clean_sub_dir}/{unique_name}"


@deconstructible
class GenerateUploadPath:
    """
    可序列化的动态上传路径生成器，用于 Django Model ImageField / FileField 的 upload_to 属性。
    """

    def __init__(self, sub_dir: str, default_ext: str = ".jpg") -> None:
        self.sub_dir = sub_dir.strip("/")
        self.default_ext = default_ext

    def __call__(self, instance: Any, filename: str) -> str:
        return build_unique_filename(self.sub_dir, filename, self.default_ext)

    def __eq__(self, other: Any) -> bool:
        return (
            isinstance(other, GenerateUploadPath)
            and self.sub_dir == other.sub_dir
            and self.default_ext == other.default_ext
        )


# 预定义各业务模块的标准动态路径生成器
sku_image_upload_to = GenerateUploadPath("sku")
sku_default_image_upload_to = GenerateUploadPath("sku")
brand_logo_upload_to = GenerateUploadPath("brands")
spu_image_upload_to = GenerateUploadPath("spu")
content_image_upload_to = GenerateUploadPath("contents")
