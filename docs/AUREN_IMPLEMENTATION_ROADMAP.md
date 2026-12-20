# AUREN — Implementation Roadmap

> Each phase includes **Current state → Proposed solution → Complexity → Dependencies → Risks → Acceptance criteria**.

---

## Phase 1 — Immediate Hardening (Zero-Downtime, Current SQLite Stack)
1. **Enable SQLite WAL Mode & Busy Timeout** (`backend/app/commerce/database.py`)
   - *Current state*: `journal_mode=delete`, no `busy_timeout`.
   - *Proposed*: Set `PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA busy_timeout=5000;`.
   - *Expected benefit*: Eliminates concurrent read/write lock contention on SQLite.
   - *Complexity*: Low | *Dependencies*: Local SSD | *Risks*: Incompatible with NFS | *Acceptance*: 50 concurrent requests with 0 lock errors.
2. **Frontend Image & Cache Optimisation** (`MediaFrame.tsx`, `ProductGallery.tsx`, `server-api.ts`)
   - *Current state*: 17.15 MB raw JPEGs via `<img>`; `cache: "no-store"` on all catalogue SSR.
   - *Proposed*: Adopt `next/image` (AVIF/WebP + `sizes`) and `revalidate: 60` + cache tags on public catalogue endpoints.
   - *Expected benefit*: 50–70% smaller image payloads, faster LCP.
   - *Complexity*: Low–Medium | *Dependencies*: Next.js Image config | *Risks*: Short staleness window on stock | *Acceptance*: `LCP < 2.0s`, 0 ESLint `no-img-element` warnings.
3. **API Rate Limiting & Checkout Idempotency**
   - *Current state*: No rate limiter; no `Idempotency-Key` table on checkout.
   - *Proposed*: Add rate limiting on auth/checkout and `payment_idempotency_keys` before real payment gateway integration.
   - *Complexity*: Medium | *Dependencies*: Redis or DB-backed limiter | *Risks*: False-positive throttling if limits too tight | *Acceptance*: Duplicate checkout with same `Idempotency-Key` returns original order without double-charge.

---

## Phase 2 — Database Scalability & BI Instrumentation
1. **PostgreSQL 16 + Alembic Migration**
   - *Current state*: Single-file SQLite + custom `sqlite3` migration runner.
   - *Proposed*: Dual-dialect/Alembic migrations, `asyncpg` pool (`pool_size=20`), `SELECT ... FOR UPDATE` on inventory, `pg_trgm`/`tsvector` search.
   - *Complexity*: High | *Dependencies*: Managed Postgres | *Risks*: Cutover downtime & timezone parity | *Acceptance*: Full pytest suite passes on Postgres; `>= 200 req/s` sustained.
2. **BI Event Instrumentation (`commerce_events`)**
   - *Current state*: No funnel, abandonment, or RTO event logging.
   - *Proposed*: Append-only `commerce_events` table + `cogs_paise` snapshot on `OrderItem` (zero measurement PII).
   - *Complexity*: Medium | *Dependencies*: Postgres | *Risks*: Event write amplification | *Acceptance*: Funnel, retention, and margin reports reconcile 100% with `orders`.

---

## Phase 3 — Grounded RAG Knowledge Base (`pgvector`)
1. **Ingestion, Hybrid Retrieval & Golden Eval**
   - *Current state*: No RAG or vector store exists.
   - *Proposed*: `pgvector` HNSW index in Postgres, structured product + policy chunking, hybrid RRF (`vector + tsvector`), citation enforcement, SQL hydration for live price/stock.
   - *Complexity*: Medium–High | *Dependencies*: Phase 2 Postgres + Embedding API | *Risks*: Stale index on catalogue edits | *Acceptance*: `Recall@5 >= 0.90`, `0%` price/stock hallucination, `0` measurement PII indexed.

---

## Phase 4 — Shopping Concierge (Single Orchestrator + Tools)
1. **Customer-Facing Concierge API & UI Drawer**
   - *Current state*: No AI shopping assistant exists.
   - *Proposed*: Single orchestrator calling `search_catalog`, `get_product_details`, `retrieve_knowledge`, `recommend_complements`, and `get_order_status` with human-in-the-loop cart confirmation and Recovery Agent kept 100% isolated.
   - *Complexity*: Medium–High | *Dependencies*: Phase 3 RAG + rate limiting | *Risks*: Prompt injection / latency spikes | *Acceptance*: `TTFT < 700ms` p50, `< 2.0s` turn p95, `0` unapproved/out-of-stock purchase suggestions.
