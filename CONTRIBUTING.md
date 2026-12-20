# Contributing to AUREN

Thank you for your interest in AUREN.

## Development Workflow

1. Create a feature branch from `main`.
2. Never commit `.env` files, database files (`*.db`, `*.sql`), backups, or real customer PII.
3. Run backend tests (`cd backend && .venv/bin/python -m pytest -q`) and frontend checks (`cd frontend && npx tsc --noEmit && npm run lint && npm run build`) before opening a pull request.
4. Keep documentation in `docs/` aligned with actual implemented behaviour.
