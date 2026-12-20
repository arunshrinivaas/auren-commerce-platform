# AUREN — Editorial Men's Lifestyle Commerce Platform

AUREN is an editorial men's lifestyle e-commerce and personal-intelligence platform built with **Next.js (App Router, TypeScript)**, **FastAPI (Python 3.12, SQLAlchemy async)**, **PostgreSQL / SQLite**, **Redis**, **Apache Kafka**, and **Google ADK**.

It combines a 100-product, 5-department catalogue (`Clothing`, `Footwear`, `Accessories`, `Form`, `Rituals`) with transactional order/inventory management, AES-256-GCM encrypted customer measurement profiles, grounded RAG product intelligence, and an event-driven integration with **RECON** (`recon-autonomous-recovery-platform`) for autonomous incident detection and human-approved recovery.

---

## 1. Business Problem & Product Vision

Modern e-commerce platforms separate storefront discovery, sizing/fit intelligence, inventory operations, and payment-order reliability into disconnected tools. AUREN unifies:
1. **Editorial Storefront & Presentation:** Fluid wide-viewport browsing across 5 departments with explicit separation between image-ready (`READY`) and `COMING_SOON` items, as well as between image readiness and commercial `is_purchasable` eligibility.
2. **Contextual & Fit Intelligence:** Deterministic size recommendations, AES-256-GCM encrypted measurement profiles, Digital Wardrobe, Personal Stylist, and Post-Purchase Care without exposing raw PII to LLMs.
3. **Operational & Recovery Reliability:** An append-only inventory movement ledger (`/atelier/inventory`), transactional outbox publishing to Kafka, and authenticated service-to-service recovery APIs (`/api/v1/internal/recovery/*`) surfaced in `/atelier/recovery`.

---

## 2. Key Features & Capabilities

- **5-Department Catalogue:** 100 products (`35` Clothing, `10` Footwear, `30` Accessories, `5` Form, `20` Rituals) and 536 variants with `READY` / `COMING_SOON` image-readiness grouping and `AVAILABLE` / `UNAVAILABLE` / `INACTIVE` commercial states.
- **Commerce & Checkout:** Guest + authenticated cart merging, INR pricing (`price_paise`), atomic stock decrement, order privacy with cryptographic guest receipt tokens, and `Form` made-to-order / bespoke workflows.
- **Inventory Management Foundation:** Immutable `inventory_movements` ledger (SQLite triggers + SQLAlchemy event guards), idempotent stock receipts (`POST /api/v1/admin/inventory/receive`), and `/atelier/inventory` operations UI.
- **Contextual Intelligence & Grounded RAG:** SQLite FTS5 / hybrid retrieval, deterministic fit/size engine, Digital Wardrobe, Personal Stylist, Outfit Visualizer, and Post-Purchase Care orchestrated via Google ADK and `TaskGateway`.
- **AUREN × RECON Event-Driven Reliability:** Transactional outbox (`commerce_outbox_events`), `AurenKafkaOutboxPublisher` (`aiokafka`, `acks="all"`, `enable_idempotence=True`), and `/atelier/recovery` operational telemetry.

---

## 3. Technology Stack

- **Frontend:** Next.js `16.5.2` (App Router, Turbopack), React, TypeScript, Tailwind CSS.
- **Backend:** Python `3.12`, FastAPI, SQLAlchemy `2.x` async, Pydantic v2, Alembic-style versioned runner (`001`–`027`).
- **Databases & Cache:** SQLite (`aiosqlite` for local-first dev) / PostgreSQL 16 (`asyncpg` for Podman/production), Redis 7.4 (optional cache/session support with local fallback).
- **Messaging:** Apache Kafka 3.9.0 (KRaft) via `aiokafka`.
- **AI / Orchestration:** Google ADK, SQLite FTS5 grounded RAG, deterministic fit/care engines.

---

## 4. System Architecture

```mermaid
flowchart LR
  User["Customer / Operator Browser"] --> FE["Next.js Frontend (:3000)"]
  FE -->|"/api/commerce/* proxy"| BE["FastAPI Backend (:8000 / :18000)"]
  BE --> DB["PostgreSQL 16 / SQLite"]
  BE --> Redis["Redis 7.4 (Optional Cache)"]
  BE -->|"Atomic Outbox"| Outbox["commerce_outbox_events"]
  Outbox -->|"AurenKafkaOutboxPublisher"| Kafka["Apache Kafka (:9092)"]
  Kafka -->|"recon.transactions.events / recon.orders.events"| RECON["RECON Recovery Platform"]
  RECON -->|"X-Service-Token + X-Idempotency-Key"| BE
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/BACKEND_ARCHITECTURE.md](docs/BACKEND_ARCHITECTURE.md), and [docs/FRONTEND_ARCHITECTURE.md](docs/FRONTEND_ARCHITECTURE.md) for full details.

---

## 5. Architecture & Documentation Index

| Document | Focus |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | High-level system architecture & component boundaries |
| [docs/BACKEND_ARCHITECTURE.md](docs/BACKEND_ARCHITECTURE.md) | FastAPI lifespan, routers, services, and error handling |
| [docs/FRONTEND_ARCHITECTURE.md](docs/FRONTEND_ARCHITECTURE.md) | Next.js App Router, BFF proxy, responsive layout, Atelier ops |
| [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) | Core commerce, inventory ledger, outbox, and intelligence tables |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | Public commerce, admin inventory, and internal recovery endpoints |
| [docs/AI_AND_RAG_ARCHITECTURE.md](docs/AI_AND_RAG_ARCHITECTURE.md) | Grounded RAG, TaskGateway, Google ADK, and privacy boundaries |
| [docs/EVENT_DRIVEN_ARCHITECTURE.md](docs/EVENT_DRIVEN_ARCHITECTURE.md) | Transactional outbox, Kafka topics, retries, and stale recovery |
| [docs/INVENTORY_AND_COMMERCE_WORKFLOWS.md](docs/INVENTORY_AND_COMMERCE_WORKFLOWS.md) | Inventory ledger, product approval, checkout, and order lifecycle |
| [docs/RECON_INTEGRATION.md](docs/RECON_INTEGRATION.md) | AUREN–RECON contracts, recovery APIs, and verification loop |
| [docs/SECURITY.md](docs/SECURITY.md) | JWT auth, RBAC, AES-256-GCM encryption, PII exclusion |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Local-first startup & Podman Compose deployment |
| [docs/TESTING.md](docs/TESTING.md) | Backend pytest, TypeScript/ESLint, and Playwright suites |
| [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | Documented scope boundaries and operational constraints |

---

## 6. Quick Start (Local-First)

```bash
# 1. Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
.venv/bin/uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000

# 2. Frontend
cd ../frontend
npm ci
cp .env.example .env.local
npm run dev
```

For full Podman deployment (`docker-compose.yml` + `compose.recon-integration.yml`) and test commands, see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) and [docs/TESTING.md](docs/TESTING.md).

---

## 7. Latest Verified Test Evidence

- **Backend regression (`21 passed, 1 skipped` in default SQLite mode):** `pytest tests/test_milestone1_outbox_kafka.py tests/test_milestone2_internal_recovery.py tests/test_milestone4_8_1_event_contract.py tests/test_inventory_foundation.py tests/test_commerce_api.py tests/test_order_privacy_m16_1.py -q` (1 real-Kafka test skipped unless `RECON_RUN_KAFKA_TESTS=1`).
- **Frontend:** `npx tsc --noEmit`, `npm run lint` (0 errors, 13 pre-existing `<img>` / unused-import warnings), and `npm run build` pass.
- **Podman Parity:** Verified live against `auren-backend` + `auren-frontend` + `recon-api` + `recon-worker` + `kafka:9092` ([docs/FINAL_E2E_ACCEPTANCE_REPORT.md](docs/FINAL_E2E_ACCEPTANCE_REPORT.md)).

---

## 8. Licensing

License is currently **undecided** pending explicit owner selection. No `LICENSE` file is included in this publication.
