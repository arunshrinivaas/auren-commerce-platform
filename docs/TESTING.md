# Testing & Verification

AUREN validates backend logic, frontend type safety, production builds, and end-to-end commerce + recovery integration through targeted test suites.

## Observed Verification Results

The following results were directly observed in the latest acceptance and parity runs:

| Suite | Scope | Latest Observed Result |
|---|---|---|
| **AUREN Acceptance & Integration** | Commerce, privacy, inventory, and outbox/recovery flows | **21 passed, 1 skipped** (in `docs/FINAL_E2E_ACCEPTANCE_REPORT.md` / acceptance runs) |
| **TypeScript Check** | `cd frontend && npx tsc --noEmit` | **0 errors** |
| **Next.js Production Build** | `cd frontend && npm run build` | **Passed** |
| **Podman Deployment Parity** | Live `/atelier/recovery`, `shipment.retried` outbox emission, `GET /api/v1/internal/recovery/admin-status` | **Verified** |

## Running Tests Locally

### Backend Pytest
```bash
cd backend
source .venv/bin/activate
pytest
```

### Frontend Checks
```bash
cd frontend
npx tsc --noEmit
npm run lint
npm run build
```

### Playwright E2E
```bash
cd frontend
npx playwright test
```

## Testing Standards

- **No Synthetic Data on Storefront**: Production customer-facing endpoints and pages exclude synthetic/demo reviews.
- **No Relaxed Assertions**: Tests validate authoritative database state, strict customer ownership, and non-zero exit behavior on failures.
