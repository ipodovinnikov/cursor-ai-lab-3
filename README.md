# REST API reference + pytest suite

This workspace contains a small **Flask** reference API for **users**, **products**, and **orders**, plus a **pytest** suite that exercises authentication, authorization, CRUD, validation, error payloads, rate limiting, and basic latency budgets.

## Setup

```bash
cd "/path/to/cursor-ai-lab-3 (AI for QA and Dev Ops)"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Running tests

| Command | Purpose |
|--------|---------|
| `pytest` | Full suite (46 tests) |
| `pytest -m performance` | Only `@pytest.mark.performance` cases |
| `PERF_BUDGET_MS=500 pytest` | Default median budget is 500 ms |
| `PERF_BUDGET_MS=2000 pytest -m performance` | Relax budget on slow CI |

## API surface (for adapting tests to another service)

- **Auth:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login` → `access_token` (JWT).
- **Users:** `GET/PUT /api/v1/users/<id>`, `GET /api/v1/users` (admin), `DELETE /api/v1/users/<id>` (admin).
- **Products:** `GET /api/v1/products`, `GET/PUT/DELETE /api/v1/products/<id>`, `POST /api/v1/products` (admin).
- **Orders:** `GET/POST /api/v1/orders`, `GET/PUT/DELETE /api/v1/orders/<id>` (delete admin-only).
- **Health:** `GET /api/v1/health` (no auth).
- **Rate limit probe:** `GET /api/v1/limited/ping` — `3/minute` (used by tests).

Point the same tests at another deployment by swapping `client` for `requests.Session` with `BASE_URL` (not included here).

## Notes

- Tests use an **in-memory SQLite** database reset **per test** for isolation.
- **429** responses are JSON with `error: rate_limited`.
- Password hashing uses fewer PBKDF2 rounds when `TESTING` is true to keep the suite fast.

## GitHub Actions (optimized CI/CD)

| Workflow | Purpose |
|----------|---------|
| [`.github/workflows/fullstack-ci-cd.yml`](.github/workflows/fullstack-ci-cd.yml) | **Caching** (`~/.cache/pip`, `~/.npm`, setup-* caches, Vite save/restore, Docker GHA). **4 parallel pytest shards** + xdist. **Security:** pip-audit/bandit, npm audit, **Trivy**, Snyk. **Blue/green** + **Actions cache rollback** for last-known-good frontend bundle. **Health checks**, **Slack**, **PagerDuty** + generic monitoring webhooks. |
| [`.github/workflows/codeql.yml`](.github/workflows/codeql.yml) | **CodeQL** SAST for Python + JavaScript (scheduled weekly + on PR/push). |

Optimization notes: [`docs/PIPELINE_OPTIMIZATION.md`](docs/PIPELINE_OPTIMIZATION.md) · Performance measurement template: [`docs/CI_PERFORMANCE.md`](docs/CI_PERFORMANCE.md).

**Secrets / variables**

| Name | Purpose |
|------|---------|
| `SLACK_WEBHOOK_URL` | Incoming webhook for CI failure summaries (`slack-notify-failures`, promote/rollback alerts). |
| `SNYK_TOKEN` | Enables Snyk OSS tests in `security-snyk` (skipped when unset). |
| `MONITORING_WEBHOOK_URL` | Optional JSON webhook (`scripts/ci/notify-monitoring.sh`). |
| `PAGERDUTY_ROUTING_KEY` | Optional PagerDuty Events v2 routing key (same script). |
| `PREVIEW_HEALTH_URL` / `PRODUCTION_HEALTH_URL` | Optional base URLs for [`scripts/ci/health-check.sh`](scripts/ci/health-check.sh) after deploy/promote. |
| `PREVIEW_URL` / `PRODUCTION_URL` | Environment URLs in GitHub Environments UI. |
| `ACTIVE_SLOT` / `TARGET_SLOT` | Optional blue/green labels for scripts. |

**Docker:** [`Dockerfile`](Dockerfile) builds the Flask API image; CI validates it with BuildKit + `type=gha` caching (see `docker-build` job).

**Vitest note:** Vite/Vitest may resolve a `package.json` three directories above `frontend/`. If `npm test` fails with “Unexpected end of file in JSON” pointing at a parent `package.json`, fix or remove that stray empty file (a corrupt `package.json` outside the repo can trigger this).
