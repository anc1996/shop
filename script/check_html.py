import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote_runner import run_remote

cmd = """
python3 -c "
for fname in ['/home/source/Django/shop/shop/static/index.html', '/home/source/Django/shop/shop/static/detail/1.html']:
    with open(fname, 'r', encoding='utf-8') as f:
        content = f.read()
    minio_cnt = content.count(':9000/shop-media')
    fdfs_cnt = content.count(':8888')
    expires_cnt = content.count('X-Amz-Expires')
    print(fname, '-> MinIO links:', minio_cnt, '| FastDFS links:', fdfs_cnt, '| Signed expiring params:', expires_cnt)
"
"""
run_remote(cmd)
