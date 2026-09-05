import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

if len(sys.argv) > 1:
    filename = sys.argv[1]
    with open(filename, "r", encoding="utf-8") as f:
        cmd = f.read()
    run_remote(cmd)
