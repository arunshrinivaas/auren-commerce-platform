# AUREN — Milestone 15.3 Failure & Recovery Report

## 1. Controlled Failure & Recovery Tests Executed

| Scenario | Execution Method | Observed Outcome | Status |
|---|---|---|---|
| Redis outage (`SIGKILL` on port `56379`) | Live `RedisCacheClient` + `/api/v1/ready` | `health_check()` returned `status: "degraded", mode: "in-memory-fallback"`; in-memory `set_json`/`get_json` succeeded; `/api/v1/ready` returned `HTTP 503` (no false-positive readiness) | **VERIFIED** |
| Redis restart recovery | Restarted `redis-server` on `127.0.0.1:56379` | `health_check()` automatically recovered to `status: "ok", mode: "redis"`; `/api/v1/ready` returned `HTTP 200` | **VERIFIED** |
| PostgreSQL restart recovery | `pg_ctl restart` on `127.0.0.1:55432` | SQLAlchemy `pool_pre_ping=True` reconnected cleanly; `/api/v1/ready` returned `HTTP 200` with `database_dialect: "postgresql"` | **VERIFIED** |
| PostgreSQL backup & isolated restore | `pg_dump -Fc` + `pg_restore` into temporary DB | Restored `>= 70` (77) public tables cleanly and dropped temporary DB; active DB untouched (`test_postgresql_backup_and_isolated_restore`) | **VERIFIED** |
| MinIO container stop/restart & S3 bucket persistence | Requires Docker/MinIO daemon | Not executable locally (`docker` and `minio` binaries unavailable) | **BLOCKED** |
| Full Compose stack restart | Requires Docker Engine | Not executable locally (`docker` not installed) | **BLOCKED** |
