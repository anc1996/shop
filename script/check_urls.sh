echo "=== Response headers ==="
curl -sI http://127.0.0.1:9081/ | head -n 6

echo "=== MinIO URLs in 9081 response ==="
python3 -c "
import urllib.request
html = urllib.request.urlopen('http://127.0.0.1:9081/').read().decode('utf-8')
print('MinIO links:', html.count(':9000/shop-media'))
print('FastDFS links:', html.count(':8888'))
print('Signed expiring params:', html.count('X-Amz-Expires'))
"

echo "=== Sample URL ==="
curl -s http://127.0.0.1:9081/ | grep -o 'http://192.168.20.2:9000/shop-media/[^"'"'"'"'"'"'"'"'"'<'\'']*' | head -n 2
