# AUREN — Operations Runbook & Deployment Checklist

## 1. Environment Variables
- **Backend**: Copy `backend/.env.example` → `backend/.env`.
  - When `ENVIRONMENT=production`, `JWT_SECRET_KEY` and `AUREN_MEASUREMENT_KEY` (base64url 32-byte key) **must** be set; startup fails closed if missing.
  - Set `CORS_ORIGINS` to exact production frontend origin(s).
- **Frontend**: Copy `frontend/.env.example` → `frontend/.env.local`.
  - Set `AUREN_API_URL` to the internal/private FastAPI URL.

## 2. Pre-Deployment Checklist
1. Take a verified online SQLite backup:
   `./scripts/backup_commerce_db.sh backend/auren_commerce.db backups`
2. Run backend tests:
   `cd backend && PYTHONPATH=. .venv/bin/pytest -q`
3. Run frontend checks & production build:
   `cd frontend && npx tsc --noEmit && npm run lint && npm run build`
4. Start backend (single worker for SQLite WAL; behind a trusted reverse proxy, pass `--proxy-headers --forwarded-allow-ips=<TRUSTED_PROXY_CIDR>` so `request.client.host` reflects the real client IP without trusting spoofed `X-Forwarded-For` headers):
   `cd backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1`
5. Start frontend:
   `cd frontend && npm run start`
6. Verify liveness and readiness:
   - `GET /api/v1/health` → `200 {"status": "ok"}`
   - `GET /api/v1/ready` → `200 {"status": "ready"}`

## 3. Database Backup & Restore
- **Backup (safe while running)**:
  `./scripts/backup_commerce_db.sh backend/auren_commerce.db backups`
- **Restore (stop FastAPI before restoring)**:
  1. Stop `uvicorn`.
  2. Run `./scripts/restore_commerce_db.sh backups/<backup_file>.db backend/auren_commerce.db`.
  3. Restart `uvicorn` and verify `GET /api/v1/ready`.

## 4. Incident & Rollback Procedure
- **Application Rollback**: Redeploy previous git tag/commit, run `npm run build` on frontend, and restart `uvicorn` + `next start`.
- **Schema/Data Rollback**: Stop `uvicorn`, restore the pre-deploy backup via `scripts/restore_commerce_db.sh`, and start the previous application version.
- **Log Correlation**: Every API error response includes `correlation_id` and `X-Correlation-ID` header; grep backend JSON logs for that `correlation_id` to trace latency and status without exposing PII.
