#!/usr/bin/env bash
set -euo pipefail

# Safe restore of AUREN commerce SQLite DB from a verified backup.
# Usage: ./scripts/restore_commerce_db.sh <backup_file> [target_db_path]

BACKUP_FILE="${1:-}"
TARGET_DB="${2:-backend/auren_commerce.db}"

if [[ -z "$BACKUP_FILE" || ! -f "$BACKUP_FILE" ]]; then
  echo "Usage: $0 <backup_file> [target_db_path]" >&2
  exit 1
fi

INTEGRITY="$(sqlite3 "$BACKUP_FILE" "PRAGMA integrity_check;")"
FK_ERRORS="$(sqlite3 "$BACKUP_FILE" "PRAGMA foreign_keys=ON; PRAGMA foreign_key_check;")"
if [[ "$INTEGRITY" != "ok" || -n "$FK_ERRORS" ]]; then
  echo "Error: backup file failed verification (integrity=$INTEGRITY, fk=$FK_ERRORS)" >&2
  exit 1
fi

if [[ -f "$TARGET_DB" ]]; then
  SAFETY_COPY="${TARGET_DB}.pre_restore_$(date -u +%Y%m%dT%H%M%SZ).bak"
  cp "$TARGET_DB" "$SAFETY_COPY"
  echo "Saved pre-restore copy: $SAFETY_COPY"
fi

rm -f "${TARGET_DB}-wal" "${TARGET_DB}-shm"
cp "$BACKUP_FILE" "$TARGET_DB"
echo "Restored $TARGET_DB from $BACKUP_FILE"
