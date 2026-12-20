# AUREN — Milestone 15.2 Disaster Recovery Validation

## 1. Scope & Safety Guarantees

- **Live Commerce Database (`commerce.db`)**: Preserved untouched throughout validation.
- **Recovery Agent Database (`recovery.db`)**: Untouched.
- **Validation Method**: Isolated temporary-directory execution via `tests/test_production_infra_m15_1.py::test_isolated_backup_and_restore_script` exercising `scripts/backup_commerce_db.sh` and `scripts/restore_commerce_db.sh`.

## 2. Verified Backup & Restore Behaviour

| Check | Mechanism | Verification Evidence | Status |
|---|---|---|---|
| Online WAL-safe SQLite backup | `scripts/backup_commerce_db.sh` (`.backup`) | `pytest tests/test_production_infra_m15_1.py -v` (`test_isolated_backup_and_restore_script` PASSED) | VERIFIED |
| Isolated restore & verification | `scripts/restore_commerce_db.sh` (`PRAGMA integrity_check` + `PRAGMA foreign_key_check`) | `pytest tests/test_production_infra_m15_1.py -v` (`test_isolated_backup_and_restore_script` PASSED) | VERIFIED |
| Redis graceful degradation | In-process fallback when Redis is unreachable | `test_redis_client_graceful_fallback_and_rate_limit` PASSED | VERIFIED |
| Object storage ownership & validation | Private media ownership and validation checks | `test_object_storage_validation_and_ownership` PASSED | VERIFIED |
| Managed PostgreSQL PITR / `pg_dump` restore | Cloud SQL / RDS automated snapshots & point-in-time recovery | No cloud PostgreSQL instance provisioned in local environment | BLOCKED |
| Multi-region S3/GCS bucket replication | Cross-region object storage versioning & lifecycle policy | No cloud object storage bucket provisioned locally | BLOCKED |

## 3. Recovery Objectives (Target vs Verified)

- **SQLite Pilot RPO / RTO**: Verified locally via automated online `.backup` and integrity-checked restore (`< 1 s` in isolated test).
- **Cloud Production RPO / RTO**: Target `RPO <= 5 min` (WAL/PITR), `RTO <= 15 min` (automated Cloud Run / ECS rollback + managed DB restore), documented in `docs/AUREN_MILESTONE_15_2_DEPLOYMENT_RUNBOOK.md`; live drill remains **BLOCKED** until staging cloud infrastructure is provisioned.
