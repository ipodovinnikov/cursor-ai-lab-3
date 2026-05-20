# CI performance measurement & reporting

This document explains **how to measure** the GitHub Actions pipeline and **how to record** improvements (for example after caching, extra parallelism, or security lane splits).

## What to measure

| Metric | Where to read it | Why it matters |
|--------|------------------|----------------|
| **Wall-clock per workflow run** | Actions → workflow run → total duration | End-to-end perceived speed. |
| **Critical path job** | Gantt chart in the run UI | The single slowest chain limits merge time. |
| **Per-job duration** | Each job header | Shows which lane dominates (tests vs Docker vs security). |
| **Cache behavior** | Step logs for `actions/cache` / `setup-python` / `setup-node` | Confirms warm caches vs cold installs. |
| **Queue time** | Job “Started” timestamp vs queued | Runner starvation shows up here, not in YAML. |

## Recommended workflow (before/after)

1. Pick a baseline branch (for example `main`) and record **3 consecutive green runs** on a typical day.
2. Apply pipeline changes in a PR; merge and repeat **3 green runs** on `main`.
3. Fill the table below with **median** job durations (not single noisy samples).

### Results template (fill manually)

| Job | Baseline median (mm:ss) | After change (mm:ss) | Δ |
|-----|-------------------------|----------------------|---|
| `security-pip` |  |  |  |
| `security-npm` |  |  |  |
| `security-trivy` |  |  |  |
| `security-snyk` |  |  |  |
| `backend-tests` (per shard max) |  |  |  |
| `frontend` |  |  |  |
| `performance-k6` |  |  |  |
| `docker-build` |  |  |  |
| **Overall workflow** |  |  |  |

> **Note:** GitHub-hosted runners vary by load. Use medians of multiple runs and keep dependency lockfiles stable while measuring.

## Automation already in-repo

- **Step summary:** the `merge-gate` job runs [`scripts/ci/write-ci-summary.sh`](../scripts/ci/write-ci-summary.sh) to append a structured summary to the GitHub Actions **Step Summary** tab.
- **k6 SLOs:** [`performance/k6/smoke-local.js`](../performance/k6/smoke-local.js) enforces latency / error budgets for the API smoke path.

## Interpreting “50% faster”

A realistic combined win comes from:

- **Parallel lanes** (4 backend shards + split security + Docker build not serialized),
- **Warm caches** (`~/.cache/pip`, `~/.npm`, Docker GHA cache, Vite cache save/restore),
- **Cheap audits** (`npm audit --package-lock-only`, Snyk skipped without token).

If one category was previously on the critical path (often `frontend` + `docker-build`), expect the largest wall-clock drop there—not necessarily uniform across all jobs.
