#!/usr/bin/env bash
set -euo pipefail

API_URL="${API_URL:-http://localhost:8787/health}"
WEB_URL="${WEB_URL:-http://localhost:3000}"

for i in $(seq 1 30); do
  if curl -fsS "$API_URL" >/dev/null 2>&1 && curl -fsS "$WEB_URL" >/dev/null 2>&1; then
    echo "healthy: $API_URL and $WEB_URL"
    exit 0
  fi
  sleep 1
done

echo "timed out waiting for $API_URL and $WEB_URL" >&2
exit 1
