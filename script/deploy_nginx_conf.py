# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from script.remote_runner import run_remote

nginx_conf = """server
{
    listen 8049;
    server_name shop.web 192.168.20.2;
    index index.html index.htm default.htm default.html;
    root /home/source/Django/shop/shop/static;
    include /www/server/panel/vhost/nginx/extension/shop.web/*.conf;
    #CERT-APPLY-CHECK--START
    # 用于SSL证书申请时的文件验证相关配置 -- 请勿删除并保持这段设置在优先级高的位置
    include /www/server/panel/vhost/nginx/well-known/shop.web.conf;
    #CERT-APPLY-CHECK--END

    #REWRITE-START URL重写规则引用,修改后将导致面板设置的伪静态规则失效
    include /www/server/panel/vhost/rewrite/html_shop.web.conf;
    #REWRITE-END

    # 静态文件直接由 Nginx 托管（最高优先级，避免静态资源穿透到 uwsgi 造成 502）
    location /static/ {
        alias /home/source/Django/shop/shop/static/;
        expires 30d;
        access_log off;
    }

    location = /index.html { # 由control固定任务生成定文件，可以直接访问
        root    /home/source/Django/shop/shop/static;
        index   index.html index.htm;
    }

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

    location / {
        # 将根路径重写到 /index.html
        # break 参数意味着一旦重写成功，Nginx 将停止进一步的重写。
        rewrite ^/$ /index.html break; 
        # 尝试查找文件或目录，如果未找到，则转发到名为@uwsgi的 upstream
        # $uri 是原始请求的 URI。
        try_files $uri $uri/ @uwsgi;
    }

    location @uwsgi {
        # uwsgi_pass 指令告诉 Nginx 如何将请求转发给 UWSGI 服务器。
        uwsgi_pass shop;
        # uwsgi_params 包含通用参数
        include uwsgi_params;
        uwsgi_connect_timeout 60;
        uwsgi_send_timeout 60;
        uwsgi_read_timeout 60;
        client_max_body_size 35m;
    }

    access_log  /www/wwwlogs/shop.web.log;
    error_log  /www/wwwlogs/shop.web.error.log;
}

upstream shop {
    # server 192.168.20.2:8051; #具体端口必须与您uWSGI配置文件中定义的端口一致
    server unix:/home/source/Django/shop/shop.sock;
}
"""

cmd = f"""
python3 - << 'EOF'
with open('/www/server/panel/vhost/nginx/html_shop.web.conf', 'w') as f:
    f.write('''{nginx_conf}''')
print("html_shop.web.conf written.")
EOF
/www/server/nginx/sbin/nginx -t && /www/server/nginx/sbin/nginx -s reload
"""

run_remote(cmd)
