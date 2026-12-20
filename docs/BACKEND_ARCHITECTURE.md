# Backend Architecture

The AUREN backend is a **Python 3.12+ / FastAPI** application using asynchronous SQLAlchemy 2.0, Pydantic v2 schemas, and modular domain routers under `backend/app/`.

## Directory Structure

```text
backend/
├── app/
│   ├── main.py                     # FastAPI app factory, CORS, lifespan, router mounting
│   ├── agents/                     # Google ADK agents & tool definitions
│   └── commerce/
│       ├── models/                 # SQLAlchemy ORM models (26 domain modules)
│       ├── routers/                # FastAPI routers mounted under /api/v1
│       ├── schemas/                # Pydantic request/response contracts
│       └── services/               # Business logic, encryption, outbox, RAG, fit, inventory
├── migrations/                     # Versioned SQLite/SQL schema migrations
├── scripts/                        # DB seeding, media audit, and operational scripts
└── tests/                          # Pytest unit, integration, and acceptance suites
```

## Registered API Router Groups (`/api/v1`)

| Domain | Router Files | Responsibility |
|---|---|---|
| **Health & Ops** | `health.py` | Liveness, readiness, and dependency diagnostics |
| **Catalogue & Discovery** | `catalog.py`, `discovery.py`, `product_intelligence.py`, `reviews.py` | 100-product catalogue, search, image-readiness grouping, editorial intelligence, authentic customer reviews |
| **Cart & Checkout** | `cart.py`, `checkout.py`, `inventory.py`, `curation.py` | Cart persistence, checkout, atomic stock reservation/receiving, curator product approval |
| **Customer & Privacy** | `account.py`, `membership.py`, `privacy.py`, `contact.py`, `form.py` | Cookie-backed auth, profile intelligence, consent management, bespoke/contact inquiries |
| **Intelligence & Try-On** | `intelligence.py`, `stylist.py`, `wardrobe.py`, `visualizer.py`, `tryon.py`, `fit.py`, `fit_intelligence.py`, `care.py`, `personalisation.py`, `commerce_intelligence.py`, `customer_intelligence.py`, `workflows.py`, `concierge.py` | TaskGateway, Digital Wardrobe, Personal Stylist, AI Outfit Visualizer, 3D Try-On & Digital Human, Fit Intelligence, Post-Purchase Care, Personalisation, Autonomous Workflows |
| **Wishlist** | `wishlist.py` | Customer wishlist persistence |
| **RECON Recovery** | `internal_recovery.py` | HMAC/service-token authenticated endpoints for incident investigation, shipment retries, payment sync, and admin status |

## Service Layer Patterns

- **Transactional Integrity**: State-changing commerce operations (order creation, inventory receiving, shipment retry) commit domain rows and `outbox_events` within the same database transaction.
- **Role-Based Access Control**: Storefront customer routes verify customer ownership via session/cookie auth (`deps.py`); curation and inventory receiving require `CURATOR` or `ADMIN` roles; internal recovery routes require `RECON_SERVICE_TOKEN` + HMAC signature verification (or `ADMIN` for `/admin-status`).
- **Fallback Resilience**: When Kafka or Redis are disabled (`KAFKA_ENABLED=false`, `REDIS_ENABLED=false`), the backend degrades gracefully to local SQLite persistence and in-process behavior without blocking startup.
