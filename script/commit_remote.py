import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = '''cd /home/source/Django/shop && git add -A && git commit -m "test: 优化登录测试脚本支持远程与本地服务无缝验证" && git log -n 5 --oneline'''
run_remote(cmd)
