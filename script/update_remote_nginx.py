# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from script.remote_runner import run_remote

script_cmd = """
python3 - << 'EOF'
import os

def update_conf(filepath):
    if not os.path.exists(filepath):
        print("File not found:", filepath)
        return
    with open(filepath, 'r') as f:
        text = f.read()
    if 'location /media/' in text:
        print(filepath, "already has location /media/")
        return
    
    # backup
    os.system(f"cp {filepath} {filepath}.bak-minio")

    media_block = '''
    # 媒体文件直接反向代理至 MinIO shop-media 存储桶
    location /media/ {
        proxy_pass http://127.0.0.1:9000/shop-media/media/;
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }
'''
    pos = text.find('location / {')
    if pos == -1:
        pos = text.find('location /')
    if pos != -1:
        text = text[:pos] + media_block + text[pos:]
        with open(filepath, 'w') as f:
            f.write(text)
        print("Updated:", filepath)
    else:
        print("Could not find insertion point in:", filepath)

update_conf('/www/server/panel/vhost/nginx/html_shop.web.conf')
update_conf('/www/server/panel/vhost/nginx/html_docs.web.conf')
EOF
/www/server/nginx/sbin/nginx -t
"""

run_remote(script_cmd)
