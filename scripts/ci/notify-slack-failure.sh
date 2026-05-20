#!/usr/bin/env bash
set -euo pipefail
WEBHOOK="${SLACK_WEBHOOK_URL:-}"
if [[ -z "$WEBHOOK" ]]; then
  echo "SLACK_WEBHOOK_URL not set; skipping Slack notification."
  exit 0
fi

TEXT="$(printf '%s\n' \
  ":x: *GitHub Actions failure*" \
  "Repository: \`${GITHUB_REPOSITORY:-unknown}\`" \
  "Workflow: \`${GITHUB_WORKFLOW:-unknown}\`" \
  "Ref: \`${GITHUB_REF_NAME:-$GITHUB_REF}\` (\`${GITHUB_SHA:0:7}\`)" \
  "Run: ${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}" \
  "" \
  "*Job summary:*" \
  "${JOB_RESULTS:-}")"

jq -nc --arg text "$TEXT" '{text:$text}' | curl -fsS -X POST -H "Content-Type: application/json" -d @- "$WEBHOOK" >/dev/null
echo "Slack failure notification sent."
