import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = '''cd /home/source/Django/shop && git add -A && git commit -m "docs: 确立多 Agent 协同规范 (Sol 架构设计 / Gemini 编码落地 / Grok 对抗审查)" && git log -n 5 --oneline'''
run_remote(cmd)
