# AUREN Milestone 15.2 — Deployment & Rollback Runbook

## 1. Pre-Deployment Checklist

1. Confirm all CI checks pass (`pytest`, `tsc`, `eslint`, `next build`, Trivy scan).
2. Run verified backup (`./scripts/backup_commerce_db.sh` or Cloud SQL snapshot).
3. Verify target secrets (`JWT_SECRET_KEY`, `AUREN_MEASUREMENT_KEY`, `COMMERCE_DATABASE_URL`, `REDIS_URL`, `S3_BUCKET_NAME`) in Secret Manager.

## 2. Staging & Production Deployment

- **Staging**: Trigger `.github/workflows/deploy-staging.yml` (`workflow_dispatch`). Runs pre-deploy checks, builds images, and executes post-deploy `/api/v1/health` + `/api/v1/ready` smoke checks.
- **Production**: Trigger `.github/workflows/deploy-production.yml` (`workflow_dispatch` gated by protected `production` GitHub environment approval).

## 3. Rollback Procedure

1. Re-route traffic to the previous verified Cloud Run revision (`gcloud run services update-traffic ... --to-revisions=<PREV>=100`).
2. If a database migration must be reverted, restore the pre-deployment snapshot (`./scripts/restore_commerce_db.sh` for SQLite or Cloud SQL PITR restore) and verify `/api/v1/ready`.
