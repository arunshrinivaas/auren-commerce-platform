#!/usr/bin/env bash
set -euo pipefail

# Online SQLite backup for AUREN commerce DB (WAL-safe) with integrity verification.
# Usage: ./scripts/backup_commerce_db.sh [db_path] [backup_dir]

DB_PATH="${1:-backend/auren_commerce.db}"
BACKUP_DIR="${2:-backups}"

if [[ ! -f "$DB_PATH" ]]; then
  echo "Error: database not found at $DB_PATH" >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/auren_commerce_${STAMP}.db"

sqlite3 "$DB_PATH" ".backup '${OUT_FILE}'"
INTEGRITY="$(sqlite3 "$OUT_FILE" "PRAGMA integrity_check;")"
FK_ERRORS="$(sqlite3 "$OUT_FILE" "PRAGMA foreign_keys=ON; PRAGMA foreign_key_check;")"

if [[ "$INTEGRITY" != "ok" || -n "$FK_ERRORS" ]]; then
  echo "Error: backup verification failed (integrity=$INTEGRITY, fk=$FK_ERRORS)" >&2
  rm -f "$OUT_FILE"
  exit 1
fi

echo "Verified backup created: $OUT_FILE"
