import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = '''cd /home/source/Django/shop && git add -A && git commit -m "feat: 将 MinIO 设为默认对象存储引擎并建立标准化 Python 3.13 依赖清单" && git log -n 5 --oneline'''
run_remote(cmd)
