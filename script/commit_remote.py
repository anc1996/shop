import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = '''cd /home/source/Django/shop && git add -A && git commit -m "chore: 优化 9081 开发服务启停脚本并移除硬编码环境变量" && git log -n 5 --oneline'''
run_remote(cmd)
