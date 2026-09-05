import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = '''cd /home/source/Django/shop && git add -A && git commit -m "docs: 补充 Python 3.13 全库升级审计矩阵、DRF最新进展与JWT方案论证" && git log -n 5 --oneline'''
run_remote(cmd)
