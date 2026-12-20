# AUREN — Milestone 15.3 Lightweight Free-Stack Architecture

## 1. Core Local-First Stack (Zero Paid Subscriptions or Mandatory External Services)

| Layer | Default Free-Stack Implementation | Optional External Adapter (Preserved, Not Required) |
|---|---|---|
| Frontend | Next.js 16.5.2, React, TypeScript, Tailwind CSS | — |
| Backend API | FastAPI, Python 3.12.6, Uvicorn, SQLAlchemy async | — |
| Relational Database | SQLite (`sqlite+aiosqlite:///./auren_commerce.db`, WAL + `PRAGMA foreign_keys=ON`) with 22 versioned migrations (`022_autonomous_workflows`) | PostgreSQL (`postgresql+asyncpg://...`) |
| Cache & Rate Limiting | `RedisCacheClient` in-memory fallback (`REDIS_URL=""`) + sliding-window in-memory rate limiter | Redis (`REDIS_URL=redis://...`) |
| Private Object Storage | `ObjectStorageService` local disk (`OBJECT_STORAGE_BACKEND=local`, `backend/uploads/private/customers/{id}/...`), MIME/size validation, customer-scoped HMAC-SHA256 signed URLs | S3 / MinIO (`OBJECT_STORAGE_BACKEND=s3`) |
| RAG & Search | SQLite FTS5 + `local_hash` embeddings (`AUREN_RAG_BACKEND=sqlite_hybrid`, `AUREN_EMBEDDING_PROVIDER=local_hash`) | — |
| AI / ADK Orchestration | Google ADK orchestration + deterministic grounded fallbacks (`AUREN_CONCIERGE_PROVIDER=deterministic_grounded`, `vision.py`, `image_gen.py`, `care.py`, `stylist.py`, `assistant.py`) | Optional `GEMINI_API_KEY` (usage-controlled; subject to provider quota/pricing terms) |

## 2. Free-Stack & Fallback Guarantees

- **Zero Mandatory Paid Services**: Core shopping, registration/auth, catalogue, search/filtering, wishlist/compare, cart/checkout simulation, encrypted measurements, Digital Wardrobe, Fit Intelligence, Post-Purchase Care, Personalisation, Commerce Intelligence, and Autonomous Workflows all run locally without Docker, PostgreSQL, Redis, S3, or any paid API key.
- **AI Provider Independence**: When `GEMINI_API_KEY` / `GOOGLE_API_KEY` is unset or external quota is exhausted, deterministic fallbacks keep Shopping Concierge, Wardrobe classification, Outfit composition, Stylist, and Care guidance functional without failing core commerce flows. Note: external Gemini API usage is NOT claimed as unlimited free—its usage is optional and governed by the user's configured provider quota/pricing.
