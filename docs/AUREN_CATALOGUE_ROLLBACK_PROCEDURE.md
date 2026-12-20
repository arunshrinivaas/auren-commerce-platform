# AUREN — Catalogue Activation Rollback Procedure

## 1. Pre-Activation Backup Reference
- **Backup File**: `backups/auren_commerce_20261216T181232Z.db`
- **Verified Integrity**: `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check` clean, `13` migrations (`013_concierge_memory`), `100` products, `536` variants.

## 2. Rollback Steps (If Activation Needs to Be Reverted)
1. Stop the FastAPI backend process (`uvicorn`).
2. Run the verified restore script:
   ```bash
   ./scripts/restore_commerce_db.sh backups/auren_commerce_20261216T181232Z.db backend/auren_commerce.db
   ```
   This saves a `.pre_restore_<timestamp>.bak` safety copy, removes stale `-wal`/`-shm` files, and restores the verified backup after re-checking `PRAGMA integrity_check` and `PRAGMA foreign_key_check`.
3. Restart `uvicorn` and verify readiness:
   - `GET /api/v1/ready` → `200 {"status": "ready"}`
4. Reindex RAG knowledge base so search reflects restored statuses:
   - `POST /api/v1/concierge/reindex` (as `ADMIN` / `CURATOR`)
