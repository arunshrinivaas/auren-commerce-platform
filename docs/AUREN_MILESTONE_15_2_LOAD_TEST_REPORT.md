# AUREN — Milestone 15.2 Load & Smoke Test Report

## 1. Execution Summary

- **Test Script**: `backend/scripts/smoke_and_load_check.py`
- **Command**: `cd backend && PYTHONPATH=. .venv/bin/python scripts/smoke_and_load_check.py`
- **Environment**: Local in-process FastAPI ASGI (`httpx.AsyncClient` with `ASGITransport`), SQLite WAL mode
- **Scope**: 60 concurrent requests distributed across:
  - `GET /api/v1/health`
  - `GET /api/v1/ready`
  - `GET /api/v1/products?page_size=12`
  - `GET /api/v1/personalisation/recommendations`

## 2. Measured Results

| Metric | Measured Value | Status |
|---|---:|---|
| Total Requests | 60 | VERIFIED |
| Errors (HTTP >= 500 or transport failure) | 0 | VERIFIED |
| Total Elapsed Wall Time | 0.624 s | VERIFIED |
| Median Latency (`p50`) | 433.61 ms | VERIFIED |
| 95th Percentile Latency (`p95`) | 586.05 ms | VERIFIED |
| 99th Percentile Latency (`p99`) | 602.22 ms | VERIFIED |

## 3. Observations & Limitations

- **Concurrency**: All 60 concurrent in-process ASGI requests completed with 0 errors in 0.624 s against the SQLite WAL commerce database.
- **Database Pool & External Network**: Because `docker`, `psql`, and `redis-server` are unavailable/not running in this local environment, sustained multi-worker PostgreSQL + Redis load testing (`k6` / `Locust` against a cloud staging cluster) remains **BLOCKED** pending staging infrastructure provisioning.
