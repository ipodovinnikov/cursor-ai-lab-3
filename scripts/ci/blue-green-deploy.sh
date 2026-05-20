#!/usr/bin/env bash
#
# Blue/green deployment helper.
#
# Slots:
#   ACTIVE_SLOT / TARGET_SLOT — logical names (e.g. blue/green k8s services, App Service slots).
#
# CI demo mode (GITHUB_ACTIONS + CI_BLUE_GREEN_DEMO=true):
#   Writes slot transitions to blue-green-state.log for workflow logs.
#
# Production: replace TODO blocks with your provider CLI (kubectl, az, aws, flyctl, …).
#
set -euo pipefail

ACTION="${1:-plan}" # plan | deploy-inactive | smoke | promote | rollback

ACTIVE="${ACTIVE_SLOT:-blue}"
TARGET="${TARGET_SLOT:-green}"
STATE_FILE="${BLUE_GREEN_STATE_FILE:-blue-green-state.log}"

inactive_slot() {
  if [[ "$ACTIVE" == "blue" ]]; then echo "green"; else echo "blue"; fi
}

log_state() {
  local msg="$1"
  echo "[blue-green] $msg"
  if [[ "${GITHUB_ACTIONS:-}" == "true" && "${CI_BLUE_GREEN_DEMO:-}" == "true" ]]; then
    echo "$(date -u +"%Y-%m-%dT%H:%M:%SZ") $msg" >>"$STATE_FILE"
  fi
}

echo "[blue-green] action=$ACTION active=$ACTIVE target=$TARGET"

case "$ACTION" in
  plan)
    log_state "plan: inactive would be $(inactive_slot)"
    ;;
  deploy-inactive)
    INACTIVE="$(inactive_slot)"
    log_state "deploy-inactive: deploying revision to inactive slot=$INACTIVE"
    # TODO: provider deploy to "$INACTIVE" (new task definition / slot swap / manifest apply)
    ;;
  smoke)
    log_state "smoke: validating TARGET=$TARGET (preview URL / internal LB)"
    # TODO: curl "${PREVIEW_BASE_URL}/api/v1/health" etc.
    if [[ -n "${PREVIEW_HEALTH_URL:-}" ]]; then
      echo "PREVIEW_HEALTH_URL is set; run scripts/ci/health-check.sh from the workflow for HTTP checks."
    fi
    ;;
  promote)
    log_state "promote: shifting traffic ACTIVE=$ACTIVE -> TARGET=$TARGET"
    # TODO: update load balancer weights / service mesh route / CDN origin to TARGET
    ;;
  rollback)
    log_state "rollback: reverting traffic to last known-good (ACTIVE=$ACTIVE)"
    # TODO: revert provider routing / redeploy previous revision digest
    if [[ -n "${ROLLBACK_RESTORE_TGZ:-}" ]]; then
      export LKNF_TGZ="$ROLLBACK_RESTORE_TGZ"
      bash scripts/ci/rollback-from-cache.sh
    fi
    ;;
  *)
    echo "Unknown action: $ACTION" >&2
    exit 2
    ;;
esac
