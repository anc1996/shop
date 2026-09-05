import json
from remote_runner import run_remote

cmd = """python3 -c "
import subprocess, json
def get_pkgs(env):
    out = subprocess.check_output(['/root/anaconda3/envs/' + env + '/bin/pip', 'list', '--format=json']).decode()
    return {p['name'].lower(): p['version'] for p in json.loads(out)}

old_p = get_pkgs('shop')
new_p = get_pkgs('shop313')

all_names = sorted(set(old_p.keys()) | set(new_p.keys()))
for name in all_names:
    ov = old_p.get(name, '-')
    nv = new_p.get(name, '-')
    print(f'{name:32} | {ov:16} | {nv:16}')
"
"""
run_remote(cmd)