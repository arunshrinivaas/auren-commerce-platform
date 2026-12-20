# AUREN Milestone 15.1 — Disaster Recovery Plan

## 1. Recovery Objectives

- **RTO (Recovery Time Objective)**: ≤ 15 minutes for container restart or database restore.
- **RPO (Recovery Point Objective)**: ≤ 24 hours (daily automated snapshots) or ≤ 5 minutes with PostgreSQL WAL archiving.

## 2. Verified Backup & Restore

- **Online Backup**: `./scripts/backup_commerce_db.sh` uses `sqlite3 .backup` (WAL-safe) and runs `PRAGMA integrity_check` + `PRAGMA foreign_key_check`.
- **Verified Restore**: `./scripts/restore_commerce_db.sh` verifies backup integrity, saves a timestamped pre-restore copy, clears `-wal`/`-shm`, and restores atomically.
- **Automated Verification**: `test_isolated_backup_and_restore_script` in `backend/tests/test_production_infra_m15_1.py` ran both scripts end-to-end against an isolated temp directory and passed.
