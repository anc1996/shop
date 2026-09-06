# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from script.remote_runner import run_remote

service_content = """[Unit]
Description=uWSGI instance for Shop Project
After=network.target

[Service]
User=root
Group=root
WorkingDirectory=/home/source/Django/shop
Environment="PATH=/root/anaconda3/envs/shop313/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
ExecStart=/root/anaconda3/envs/shop313/bin/uwsgi --ini uwsgi.ini
Restart=always
KillSignal=SIGQUIT
Type=notify
NotifyAccess=all
StandardError=syslog

[Install]
WantedBy=multi-user.target
"""

cmd = f"""
python3 - << 'EOF'
with open('/etc/systemd/system/shop.service', 'w') as f:
    f.write('''{service_content}''')
print("shop.service written.")
EOF
systemctl daemon-reload
"""

run_remote(cmd)
