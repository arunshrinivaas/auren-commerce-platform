# AUREN — Milestone 17.0 Baseline Architecture Audit

## 1. Stack & Local-First Status

- **Backend**: FastAPI + Python 3.12.6 + SQLAlchemy async (`backend/app/main.py`), with 26 commerce router modules under `backend/app/commerce/routers/` (`account`, `care`, `cart`, `catalog`, `checkout`, `commerce_intelligence`, `concierge`, `contact`, `curation`, `discovery`, `fit`, `fit_intelligence`, `form`, `health`, `intelligence`, `membership`, `personalisation`, `privacy`, `reviews`, `stylist`, `visualizer`, `wardrobe`, `wishlist`, `workflows`, `deps`).
- **Frontend**: Next.js 16.5.2 (App Router, Turbopack), React, TypeScript, Tailwind CSS 4 (`31` `page.tsx` routes under `frontend/app/`).
- **Database**: SQLite (`sqlite+aiosqlite:///./auren_commerce.db`, WAL + `PRAGMA foreign_keys=ON`). Latest migration in `schema_migrations`: **`022_autonomous_workflows`** (`applied_at: 2026-12-17T08:17:43+00:00`).
- **Optional Infrastructure Adapters (Preserved, Not Required)**: PostgreSQL (`asyncpg`), Redis (`RedisCacheClient` with in-memory fallback), S3/MinIO (`ObjectStorageService` defaulting to `local` disk).

## 2. Architectural Observations

- **Strengths**: Clean separation between commerce core, privacy/encryption (AES-256-GCM measurements, consent history), BFF proxy (`/api/commerce/[...path]`), and `HttpOnly` cookie sessions (`auren_token`, `auren_order_receipt`).
- **Inconsistencies / Duplication**:
  - Dual conversational UI surfaces (`/concierge` page vs global `UnifiedAurenAssistant` drawer) maintain separate client-side conversation histories.
  - Standard RTW orders (`CONFIRMED` / `DELIVERED`) lack customer self-service cancellation or return-request endpoints/UI (only Atelier Bespoke manufacturing orders have staff/admin cancellation).
  - `/account/orders` does not surface a `"Leave a Review"` workflow for delivered orders even though `POST /api/v1/products/{slug}/reviews` is implemented.
