import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = """
ps aux | grep 9081 | grep -v grep
cat /home/source/Django/shop/logs/runserver-9081.log | tail -n 20
curl -sI http://127.0.0.1:9081/ | head -n 5
"""
run_remote(cmd)
