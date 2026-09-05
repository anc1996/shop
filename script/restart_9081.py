import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = """
pkill -f "runserver 0.0.0.0:9081" || true
sleep 1
bash /home/source/Django/shop/script/start_9081.sh
"""
run_remote(cmd)
