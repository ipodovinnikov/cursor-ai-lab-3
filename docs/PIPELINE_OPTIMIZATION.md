# CI/CD pipeline optimization notes

This document summarizes **likely bottlenecks** in a typical React + Flask pipeline and the **optimizations** implemented in this repository’s GitHub Actions workflows.

## Implemented optimizations

| Area | Change | Why it helps |
|------|--------|----------------|
| **Dependency caching** | `~/.cache/pip` + `setup-python` pip cache; `~/.npm` + `setup-node` npm cache; **Vite** restore-after-`npm ci` + `actions/cache/save`; Docker **GHA** layer cache | Speeds cold installs and rebuilds on warm branches. |
| **Parallel tests** | Backend **4 matrix shards** + `pytest-xdist`; frontend **Vitest** parallel workers (`npm run test:ci`) | More runners + more cores per shard shortens the test critical path. |
| **Security (deps + vuln scan)** | `security-pip` (`pip-audit`, `bandit`), `security-npm` (`npm audit` lockfile), `security-trivy` (Trivy fs), `security-snyk` (token-gated) | Parallel security lanes; SAST depth still primarily in **`codeql.yml`**. |
| **Blue/green + rollback** | `blue-green-deploy.sh` + **Actions cache** `lknf-fe-*` bundle saved on **promote**, restored on **rollback** | Automates “last known good” static bundle rollback without external object storage (replace with S3/R2 for prod). |
| **Monitoring / alerting** | `notify-monitoring.sh` supports **`MONITORING_WEBHOOK_URL`** + **`PAGERDUTY_ROUTING_KEY`**; Slack via **`SLACK_WEBHOOK_URL`** | Multi-channel notifications for CI + deploy outcomes. |
| **Docker layer caching** | `docker/build-push-action` with `cache-from` / `cache-to: type=gha,mode=max` + Dockerfile `RUN --mount=type=cache,target=/root/.cache/pip` | Reuses image layers and pip download cache across CI runs (big win when dependencies are stable). |
| **Performance testing** | `waitress-serve` + **k6** smoke (`performance/k6/smoke-local.js`) with p95 / error-rate thresholds | Catches latency/availability regressions on a real HTTP path. |
| **Deploy health checks** | `scripts/ci/health-check.sh` after deploy/promote using `PREVIEW_HEALTH_URL` / `PRODUCTION_HEALTH_URL` (optional vars) | Fails promotion early if the new revision is not actually healthy. |
| **Slack failure alerts** | `slack-notify-failures` job + `scripts/ci/notify-slack-failure.sh` using `SLACK_WEBHOOK_URL` | Surfaces CI regressions in a channel without watching Actions. |
| **Safety rails** | `timeout-minutes`, shard `fail-fast: false`, `concurrency` cancel-in-progress | Avoids hung runners and stacked duplicate runs. |

## “~50% faster” — what actually moves the needle

Pipeline time is dominated by **install + compile + test + security + Docker**. The changes above target the biggest buckets:

1. **More parallelism** (4 backend shards + split security + Trivy + Docker build in parallel) reduces the **critical path** versus a single “mega job”.
2. **Docker GHA cache + pip mount cache** reduces repeated download/install work on warm branches (often **25–40%** faster Docker steps alone after the first successful run).
3. **Lockfile-only npm audit** avoids an extra `npm ci` in the npm security lane.
4. **Snyk skipped without token** avoids paying Node install cost on every PR in OSS-style repos.

> Exact “50%” depends on runner queue time, cache warmth, and dependency churn—measure with GitHub’s job timeline before/after on `main`.

## Common bottlenecks (AI-style triage)

1. **Cold installs dominate**  
   Prefer lockfiles, caches, and **split audits** from tests. Use Docker layer caching when you build images every commit.

2. **Tests are serial by accident**  
   Prefer **sharding + xdist** and parallel UI tests over one long job.

3. **Frontend build blocks everything**  
   Keep lint/unit tests parallel with backend; consider **skipping production builds** on paths that cannot affect assets (optional `paths-filter`).

4. **CodeQL is slow**  
   Keep CodeQL in a **separate workflow** (as here) if you want PR merges fast.

5. **Performance tests without budgets**  
   Keep k6 thresholds strict enough to catch regressions but loose enough to avoid flaky CI.

6. **Deploy without smoke/rollback**  
   Add **HTTP health checks** after promote and use **Actions cache / object storage** for last-known-good artifacts (see [`CI_PERFORMANCE.md`](CI_PERFORMANCE.md) for measuring impact).

## pip-audit triage: pytest advisory

`pip-audit` may report **GHSA-6w46-j5rx-g56g** for some `pytest` versions. The workflow currently **ignores** that advisory until all developer Python versions can move to a fixed `pytest` release. Remove `--ignore-vuln` once upgraded.

## Next upgrades (when you outgrow “basic”)

- **Path filters** (`dorny/paths-filter` or `paths:`) so unrelated apps skip work.  
- **OIDC** deploy to AWS/Azure/GCP instead of long-lived tokens.  
- **DORA metrics**: export job timings to your observability stack (duration, cache hit rate).  
- **Artifact-based rollback**: store last-known-good deployment bundle (Actions cache in this repo; use S3/GCS for production durability).  
- **Measure regressions**: follow [`CI_PERFORMANCE.md`](CI_PERFORMANCE.md).
