#!/usr/bin/env bash
# Append CI performance / architecture notes to GitHub Actions step summary.
set -euo pipefail

SUMMARY="${GITHUB_STEP_SUMMARY:-/dev/null}"

{
  echo "## CI performance snapshot"
  echo ""
  echo "| Parallel lane | Purpose |"
  echo "|---|---|"
  echo "| \`security-pip\` | pip-audit + bandit |"
  echo "| \`security-npm\` | npm audit (lockfile) |"
  echo "| \`security-trivy\` | Trivy filesystem CVE scan |"
  echo "| \`security-snyk\` | Snyk OSS (token-gated) |"
  echo "| \`backend-tests\` × 4 | pytest-xdist per shard |"
  echo "| \`frontend\` | Vitest parallel + Vite cache |"
  echo "| \`performance-k6\` | k6 smoke SLO |"
  echo "| \`docker-build\` | Docker + GHA layer cache |"
  echo ""
  echo "**Caching:** \`~/.cache/pip\`, \`~/.npm\`, setup-python/npm caches, Vite, Docker BuildKit GHA cache, Actions cache for last-known-good bundle on promote."
  echo ""
  echo "Fill before/after timings in [\`docs/CI_PERFORMANCE.md\`](docs/CI_PERFORMANCE.md) using the GitHub Actions job timeline."
} >>"$SUMMARY"

echo "Wrote step summary."
