# AUREN Milestone 15.1 — Production Database Architecture

## 1. SQLite (Local / Pilot) vs. PostgreSQL (Production)

- **Local Development & Automated Tests**: Retain `sqlite+aiosqlite:///auren_commerce.db` with WAL, `busy_timeout=5000`, `PRAGMA foreign_keys=ON`, and the 22 versioned migrations (`001`–`022`).
- **Production Target**: `postgresql+asyncpg://...` with SQLAlchemy async connection pooling (`pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`, `pool_recycle=1800`).
- **Dialect Guard**: `database.py` applies SQLite `PRAGMA`s only when `commerce_database_url.startswith("sqlite")`, enabling seamless PostgreSQL engine initialization.

## 2. Migration & Cutover Strategy

1. Pre-cutover verified SQLite backup via `./scripts/backup_commerce_db.sh`.
2. Provision PostgreSQL 16 schema from `CommerceBase.metadata` (or Alembic baseline) and stream table rows in topological FK order (`departments -> categories -> collections -> products -> variants -> customers -> orders -> order_items -> intelligence/workflows`).
3. Verify row counts, foreign keys, and `/api/v1/ready` health before switching DNS/traffic.
4. Rollback: keep SQLite snapshot intact; revert `COMMERCE_DATABASE_URL` if cutover verification fails.
