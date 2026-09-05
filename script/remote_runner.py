import sys, os, paramiko

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HOST = "192.168.20.2"
PORT = 22
USER = "root"
PASS = "123456"

def get_ssh():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, port=PORT, username=USER, password=PASS, timeout=30)
    return ssh

def run_remote(command):
    ssh = get_ssh()
    print(f">>> {command}")
    stdin, stdout, stderr = ssh.exec_command(command)
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    if out:
        print(out)
    if err:
        print("STDERR:", err)
    ssh.close()
    return out, err

def sftp_upload(local_path, remote_path):
    ssh = get_ssh()
    sftp = ssh.open_sftp()
    print(f"Uploading {local_path} -> {remote_path}")
    sftp.put(local_path, remote_path)
    sftp.close()
    ssh.close()

if __name__ == '__main__':
    if len(sys.argv) > 1:
        run_remote(sys.argv[1])
