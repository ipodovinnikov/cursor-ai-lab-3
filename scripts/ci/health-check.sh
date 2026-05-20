#!/usr/bin/env bash
# Poll a health URL until success or timeout. Used after promote / deploy.
# Usage: HEALTH_URL=https://api.example.com bash scripts/ci/health-check.sh
set -euo pipefail

BASE="${HEALTH_URL:-}"
PATH_SUFFIX="${HEALTH_PATH:-/api/v1/health}"
MAX_ATTEMPTS="${HEALTH_MAX_ATTEMPTS:-30}"
SLEEP_SEC="${HEALTH_SLEEP_SEC:-3}"

if [[ -z "$BASE" ]]; then
  echo "HEALTH_URL not set; skipping health check."
  exit 0
fi

URL="${BASE%/}${PATH_SUFFIX}"

echo "Health check: $URL (max ${MAX_ATTEMPTS} attempts, sleep ${SLEEP_SEC}s)"

for i in $(seq 1 "$MAX_ATTEMPTS"); do
  if curl -fsS "$URL" >/dev/null; then
    echo "Health check passed on attempt $i"
    exit 0
  fi
  echo "Attempt $i failed; retrying..."
  sleep "$SLEEP_SEC"
done

echo "Health check failed after $MAX_ATTEMPTS attempts" >&2
exit 1
