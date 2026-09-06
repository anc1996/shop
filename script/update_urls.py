# -*- coding: utf-8 -*-
import os

url_file = os.path.join("shop", "urls.py")
with open(url_file, "r", encoding="utf-8") as f:
    content = f.read()

# Add imports
old_import = "from django.urls import path,re_path,include"
new_import = """from django.urls import path, re_path, include
from django.conf import settings
from django.views.generic import RedirectView"""

if old_import in content:
    content = content.replace(old_import, new_import, 1)

# Add media redirect route
target = "# agent: 智能Agent模块\n    re_path(r'^agent/', include(('agent.urls', 'agent'), namespace='agent')),"
if target not in content:
    # try matched pattern
    for line in content.splitlines():
        if "agent.urls" in line:
            target = line
            break

media_block = """    # media: 媒体资源路由（兼容 9081 开发端口直连与 /media/ 相对路径访问）
    re_path(
        r'^media/(?P<path>.*)$',
        RedirectView.as_view(
            url=f"{settings.MINIO_ENDPOINT}/{settings.MINIO_BUCKET}/media/%(path)s",
            permanent=False,
        ),
        name='media_redirect',
    ),
"""

if "media_redirect" not in content:
    # insert before the closing bracket of urlpatterns
    r_pos = content.rfind("]")
    if r_pos != -1:
        content = content[:r_pos] + media_block + content[r_pos:]

with open(url_file, "w", encoding="utf-8") as f:
    f.write(content)
print("shop/urls.py updated successfully!")
