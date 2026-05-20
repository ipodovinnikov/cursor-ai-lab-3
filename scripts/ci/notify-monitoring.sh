#!/usr/bin/env bash
# Generic monitoring + alerting hooks for CI/CD.
#
# 1) Generic JSON webhook (SIEM, custom collector):
#    MONITORING_WEBHOOK_URL
#
# 2) PagerDuty Events API v2 (recommended integration key / routing key):
#    PAGERDUTY_ROUTING_KEY
#
set -euo pipefail

STATUS="${1:-unknown}"
WORKFLOW="${GITHUB_WORKFLOW:-local}"
RUN_URL="${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}"
SHA="${GITHUB_SHA:-}"
REF="${GITHUB_REF:-}"

send_generic() {
  local url="${MONITORING_WEBHOOK_URL:-}"
  if [[ -z "$url" ]]; then
    return 0
  fi
  local payload
  payload="$(jq -nc \
    --arg status "$STATUS" \
    --arg workflow "$WORKFLOW" \
    --arg run_url "$RUN_URL" \
    --arg sha "$SHA" \
    --arg ref "$REF" \
    '{source:"github-actions",status:$status,workflow:$workflow,run_url:$run_url,sha:$sha,ref:$ref}')"
  curl -fsS -X POST -H "Content-Type: application/json" --data "$payload" "$url" >/dev/null
  echo "Monitoring webhook sent ($STATUS)."
}

send_pagerduty() {
  local rk="${PAGERDUTY_ROUTING_KEY:-}"
  if [[ -z "$rk" ]]; then
    return 0
  fi
  local summary="[$WORKFLOW] $STATUS ($GITHUB_REPOSITORY)"
  local payload
  payload="$(jq -nc \
    --arg rk "$rk" \
    --arg summary "$summary" \
    --arg run_url "$RUN_URL" \
    --arg st "$STATUS" \
    '{
      routing_key: $rk,
      event_action: "trigger",
      payload: {
        summary: $summary,
        source: "github-actions",
        severity: "warning",
        custom_details: { run_url: $run_url, status: $st }
      }
    }')"
  curl -fsS -X POST -H "Content-Type: application/json" \
    --data "$payload" \
    "https://events.pagerduty.com/v2/enqueue" >/dev/null
  echo "PagerDuty event submitted ($STATUS)."
}

send_generic || true
send_pagerduty || true

if [[ -z "${MONITORING_WEBHOOK_URL:-}" && -z "${PAGERDUTY_ROUTING_KEY:-}" ]]; then
  echo "No MONITORING_WEBHOOK_URL or PAGERDUTY_ROUTING_KEY; skipping monitoring ($STATUS)."
fi
