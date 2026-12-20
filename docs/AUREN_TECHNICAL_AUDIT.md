# AUREN — Technical, Scalability, BI & Security Audit

> **Scope**: Evidence-based architectural assessment of the existing AUREN platform (`FastAPI` + `SQLAlchemy Async` + `SQLite` + `Next.js 16 App Router` + isolated `Google ADK Recovery Agent`). No production data, frozen backups, checkout logic, or Recovery Agent files were modified.

---

## 1. Performance & Concurrency Findings

### 1.1 SQLite Journal Mode & Write Contention
- **Current state**: `backend/app/commerce/database.py` (`_set_sqlite_pragma`, lines 29–34) only executes `PRAGMA foreign_keys=ON`. Live `backend/auren_commerce.db` runs in `journal_mode=delete`, `synchronous=2` (`FULL`), with no `PRAGMA busy_timeout`.
- **Evidence**: Observed `PRAGMA journal_mode` = `delete` and `PRAGMA synchronous` = `2` on `backend/auren_commerce.db` (1.40 MB, 129 indexes).
- **Proposed solution**: Enable `PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL`, and `PRAGMA busy_timeout=5000` in `_set_sqlite_pragma` for single-node SQLite; migrate to PostgreSQL (`asyncpg`) for multi-worker production.
- **Expected benefit**: Eliminates reader-writer blocking and `database is locked` errors under concurrent cart/checkout traffic.
- **Complexity**: Low (SQLite pragmas) / High (PostgreSQL migration).
- **Dependencies**: Single-host local disk for WAL; `asyncpg` + managed Postgres for production.
- **Risks**: WAL files (`-wal`, `-shm`) cannot be used on network-mounted filesystems (NFS/EFS).
- **Acceptance criteria**: 50 concurrent mixed read/write requests pass with 0 `OperationalError` locks and p95 write latency `< 25ms`.

### 1.2 Uncached SSR Fetches & Image Delivery
- **Current state**: `frontend/lib/server-api.ts` (line 23) passes `cache: "no-store"` on all SSR catalogue fetches, and `frontend/app/shop/page.tsx` / `page.tsx` set `export const dynamic = "force-dynamic"`. `MediaFrame.tsx` and `ProductGallery.tsx` render raw `<img>` tags rather than `next/image`.
- **Evidence**: `frontend/public/images` holds **60 files totaling 17.15 MB** (average ~286 KB/image, unresized JPEGs); `npm run lint` emits 3 `@next/next/no-img-element` warnings (`ProductGallery.tsx:305`, `MediaFrame.tsx:39,51`). `.next/static/chunks` has 22 JS chunks (`755.2 KB` raw) and 1 CSS chunk (`48.2 KB` raw).
- **Proposed solution**: Add short-TTL ISR / tag-based revalidation (`next: { revalidate: 60, tags: ["catalog"] }`) for public catalogue endpoints while keeping cart/account/checkout `no-store`; adopt `next/image` with `sizes` and `AVIF/WebP` optimisation.
- **Expected benefit**: 50–70% reduction in image bytes transferred and lower backend SSR load.
- **Complexity**: Low–Medium.
- **Dependencies**: Cache-invalidation webhook/hook when `CURATOR`/`ADMIN` approves a product.
- **Risks**: Stale stock badges on ISR pages if not paired with client/short-TTL revalidation on PDP.
- **Acceptance criteria**: Homepage & `/shop` LCP `< 2.0s`, image payload reduced by `>= 50%`, zero ESLint `no-img-element` warnings.

### 1.3 Catalogue Query Patterns & N+1 Prevention
- **Current state**: `catalog_service.py` uses `selectinload` for `department`, `category`, `collection`, `images`, and `variants`, preventing N+1 loops on `/products` and `/products/{slug}`. Search uses `ILIKE '%q%'` (`catalog_service.py:217-222`), which forces full-table scans as catalogue grows.
- **Evidence**: Local 100-product `list_products` p50 = `4.31ms`, p95 = `7.89ms` — fast at 100 rows, but `ILIKE` cannot use B-tree indexes.
- **Proposed solution**: Add PostgreSQL `pg_trgm` GIN index or `tsvector` full-text index (plus hybrid semantic search in RAG phase).
- **Expected benefit**: Sub-15ms search at 10,000+ SKUs.
- **Complexity**: Medium.
- **Dependencies**: PostgreSQL migration.
- **Risks**: Index write overhead on bulk catalogue imports.
- **Acceptance criteria**: Search query p95 `< 20ms` at 10k synthetic SKUs.

---

## 2. Database Scalability (SQLite → PostgreSQL Migration Plan)

- **Current state**: Single-file SQLite (`sqlite+aiosqlite:///./auren_commerce.db`) with 129 indexes and custom `sqlite3` migration runner (`backend/app/commerce/migrations/runner.py`).
- **Evidence**: `runner.py` uses SQLite-specific `PRAGMA` statements and `sqlite3` connections; ORM models in `backend/app/commerce/models/` use standard SQLAlchemy 2.0 typed mappings (`String`, `Integer`, `Boolean`, `DateTime(timezone=True)`, `Text`).
- **Proposed solution**:
  1. Introduce Alembic (or dual-dialect migration runner) supporting `postgresql+asyncpg://`.
  2. Configure `create_async_engine(..., pool_size=20, max_overflow=10, pool_pre_ping=True)` and `READ COMMITTED` + `SELECT ... FOR UPDATE` on `product_variants` and `form_fabric_materials` during checkout.
  3. Execute offline cutover script: freeze writes → `pgloader` / typed Python ETL → verify row counts, sequences, and `OrderMeasurementSnapshot` ciphertext integrity → switch connection string.
- **Expected benefit**: True multi-worker FastAPI scaling, row-level locking on inventory, and point-in-time recovery (PITR).
- **Complexity**: High.
- **Dependencies**: Managed PostgreSQL 16+, Alembic setup, staging rehearsal.
- **Risks**: SQLite `DateTime` naive/aware quirks and `CHECK`/`partial unique index` syntax differences.
- **Acceptance criteria**: All 30+ pytest suites pass against Postgres; zero stock oversell under 50 concurrent checkout requests.

---

## 3. Business Intelligence & Missing Event Instrumentation

- **Current state**: Transactional tables exist (`orders`, `order_items`, `carts`, `cart_items`, `manufacturing_orders`, `bespoke_commissions`), enabling retrospective revenue/order queries, but there is **no event-tracking or analytics table/pipeline**.
- **Evidence**: Inspected `backend/app/commerce/models/` and `routers/` — no `analytics_events`, `cart_abandonment`, `rto_reason`, or `inventory_ledger` tables exist.
- **Proposed solution**: Add an append-only `commerce_events` table (or warehouse stream) capturing `product_view`, `filter_applied`, `add_to_cart`, `remove_from_cart`, `checkout_started`, `checkout_failed`, `order_completed`, `return_requested`, `rto_recorded`, plus `cogs_paise` on `OrderItem` / `ProductVariant` snapshots (strictly excluding measurement PII!).
- **Expected benefit**: Enables accurate gross/contribution margin, funnel drop-off, cart abandonment, cohort retention, inventory ageing, and RTO reporting.
- **Complexity**: Medium.
- **Dependencies**: Privacy review ensuring zero measurement values enter analytics events.
- **Risks**: High-volume event writes slowing SQLite if not buffered/async.
- **Acceptance criteria**: End-to-end funnel events recorded for 100% of checkout sessions with zero measurement PII in event payloads.

---

## 4. Security, Privacy & Reliability Review

| Control | Current State & Evidence | Gap / Recommendation |
| :--- | :--- | :--- |
| **Authentication & RBAC** | JWT + `require_roles` / `require_entitlement` (`deps.py`, `security.py`); production fails closed if `JWT_SECRET_KEY` missing (`config.py:86-87`). | Add refresh-token rotation and explicit API rate limiting (`slowapi` / Redis) on `/auth/login`, `/auth/register`, and `/checkout`. |
| **Measurement Encryption & Consent** | AES-256-GCM with AAD binding (`customer_id:profile_id:key_version:payload_version`), fail-closed historical key ring (`encryption.py`), explicit consent & immutable audit (`privacy.py`). | Strong foundation; keep measurements strictly excluded from RAG indexes, LLM prompts, and BI events. |
| **Checkout & Payment Idempotency** | Atomic stock/fabric decrement and cart clear (`order_service.py`), simulated payment only. | Add mandatory `Idempotency-Key` header + `payment_idempotency_keys` table before integrating Razorpay/Stripe. |
| **CORS & Secrets** | `allow_methods=["*"]`, `allow_headers=["*"]` in `main.py:35-36`; `.env` loaded via `dotenv`. | Restrict `allow_methods` and `allow_headers` in production; store keys in Secret Manager / KMS. |
| **Recovery Agent Isolation** | `backend/app/agents/agent.py` is read-only incident investigation (`recovery.db` separate). | Maintain strict network/DB isolation; do not share customer shopping tools with Recovery Agent. |
