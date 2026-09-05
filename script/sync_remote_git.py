import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import sftp_upload, run_remote

for p in glob.glob('script/*'):
    if os.path.isfile(p):
        norm = p.replace(os.sep, '/')
        remote_p = f"/home/source/Django/shop/{norm}"
        sftp_upload(p, remote_p)

# Also commit on remote
cmd = """
cd /home/source/Django/shop
git add -A
git commit -m "feat: 升级 Celery 服务至 Python 3.13，适配 MinIO 公开读直链与清理全库 FastDFS 引用"
git log -n 3 --oneline
"""
run_remote(cmd)
