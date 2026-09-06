# -*- coding: utf-8 -*-
import os

# 1. Update goods/models.py
goods_path = os.path.join('shop', 'apps', 'goods', 'models.py')
with open(goods_path, 'r', encoding='utf-8') as f:
    content = f.read()

old_import = 'from shop.utils.models import BaseModel'
new_import = '''from shop.utils.models import BaseModel
from shop.utils.upload_utils import (
    sku_image_upload_to,
    sku_default_image_upload_to,
    brand_logo_upload_to,
)'''
if old_import in content and 'sku_image_upload_to' not in content:
    content = content.replace(old_import, new_import, 1)

old_brand_logo = "logo = models.ImageField(verbose_name='Logo图片')"
new_brand_logo = "logo = models.ImageField(upload_to=brand_logo_upload_to, verbose_name='Logo图片')"
if old_brand_logo in content:
    content = content.replace(old_brand_logo, new_brand_logo, 1)

old_sku_default = "default_image = models.ImageField(max_length=200, default='', null=True, blank=True, verbose_name='默认图片')"
new_sku_default = "default_image = models.ImageField(upload_to=sku_default_image_upload_to, max_length=200, default='', null=True, blank=True, verbose_name='默认图片')"
if old_sku_default in content:
    content = content.replace(old_sku_default, new_sku_default, 1)

old_sku_image = "image = models.ImageField(verbose_name='图片')"
new_sku_image = "image = models.ImageField(upload_to=sku_image_upload_to, verbose_name='图片')"
if old_sku_image in content:
    content = content.replace(old_sku_image, new_sku_image, 1)

with open(goods_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('goods/models.py updated.')

# 2. Update contents/models.py
contents_path = os.path.join('shop', 'apps', 'contents', 'models.py')
with open(contents_path, 'r', encoding='utf-8') as f:
    c_content = f.read()

c_old_import = 'from shop.utils.models import BaseModel'
c_new_import = '''from shop.utils.models import BaseModel
from shop.utils.upload_utils import content_image_upload_to'''
if c_old_import in c_content and 'content_image_upload_to' not in c_content:
    c_content = c_content.replace(c_old_import, c_new_import, 1)

c_old_img = "image = models.ImageField(null=True, blank=True, verbose_name='图片')"
c_new_img = "image = models.ImageField(upload_to=content_image_upload_to, null=True, blank=True, verbose_name='图片')"
if c_old_img in c_content:
    c_content = c_content.replace(c_old_img, c_new_img, 1)

with open(contents_path, 'w', encoding='utf-8') as f:
    f.write(c_content)
print('contents/models.py updated.')
