#!/usr/bin/env bash
set -Eeuo pipefail

# Run this script on 192.168.20.2 from the Shop project directory.
PROJECT_DIR="${SHOP_PROJECT_DIR:-/home/source/Django/shop}"
PYTHON_EXEC="${SHOP_PYTHON_EXEC:-/root/anaconda3/envs/shop/bin/python}"
REDIS_HOST="${SHOP_REDIS_HOST:-127.0.0.1}"
REDIS_PORT="${SHOP_REDIS_PORT:-6379}"
MINIO_ENDPOINT="${MINIO_ENDPOINT:-http://127.0.0.1:9000}"

cd "$PROJECT_DIR"
export PATH="$(dirname "$PYTHON_EXEC"):$PATH"

echo "[shop] Django checks"
"$PYTHON_EXEC" manage.py check
"$PYTHON_EXEC" manage.py shell -c \
  "from django.db import connections; connections['default'].cursor().execute('SELECT 1'); print('database: ok')"

echo "[shop] Redis"
if [[ -n "${SHOP_REDIS_PASSWORD:-}" ]]; then
  REDISCLI_AUTH="$SHOP_REDIS_PASSWORD" redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping
else
  redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping
fi

echo "[shop] MinIO health"
curl --fail --silent --show-error "$MINIO_ENDPOINT/minio/health/live" >/dev/null
curl --fail --silent --show-error "$MINIO_ENDPOINT/minio/health/ready" >/dev/null
echo "minio: ok"

echo "[shop] Shop Celery worker"
celery_ping_output="$("$PYTHON_EXEC" -m celery -A celery_tasks.main:celery_app inspect ping --timeout=5 2>&1)"
printf '%s\n' "$celery_ping_output"
if ! grep -q 'shop-worker@' <<<"$celery_ping_output"; then
  echo "shop worker ping missing (another project's worker is not sufficient)" >&2
  exit 1
fi
echo "shop services: ok"
