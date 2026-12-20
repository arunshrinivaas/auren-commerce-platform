# AUREN — Milestone 6: Grounded RAG & AI Shopping Concierge Audit

## 1. Existing Architecture & Codebase Findings
- **Prior Docs Inspected**: `docs/AUREN_RAG_ARCHITECTURE.md`, `docs/AUREN_AGENTIC_AI_DESIGN.md`, `docs/AUREN_TECHNICAL_AUDIT.md`, `docs/AUREN_PRODUCTION_READINESS_AUDIT.md`.
- **Current State**: No customer-facing RAG index, embedding pipeline, or Concierge API/UI exists yet.
- **Commerce Modules Inspected**:
  - `Product`, `ProductVariant`, `Category`, `Department`, `ProductApparelSpec`, `ProductRitualSpec`, `ProductObjectSpec` (`backend/app/commerce/models/`).
  - `ProductReview`, `ReviewAttribute`, `ReviewResponse` (`backend/app/commerce/models/reviews.py`) — verified non-demo `PUBLISHED` reviews and fit feedback (`RUNS_SMALL`, `TRUE_TO_SIZE`, `RUNS_LARGE`).
  - `fit_service.py` (`get_product_fit_guide`) — deterministic sizing guidance without fabricated garment charts.
  - `discovery_service.py` (`_build_comparison_rows`) — category-aware comparison matrices.
  - `privacy_service.py` & `CustomerMeasurementProfile` — AES-256-GCM encrypted measurements, strictly excluded from RAG/LLM contexts.
- **Runtime & Dependency Reality**:
  - `google.genai` and `google.adk` are installed; `pgvector`, `psycopg`, `asyncpg`, `numpy` are not installed; `GEMINI_API_KEY` and `PGVECTOR_DATABASE_URL` are unset.
  - SQLite `FTS5` is compiled and enabled (`FTS5: True`) in the Python runtime.

## 2. Retrieval Backend & Orchestration Strategy
- **PostgreSQL + pgvector + tsvector Evaluation**: Recommended for multi-replica production deployments (`HNSW` vector index + `GIN` `tsvector` + metadata pre-filtering in one SQL transaction).
- **Local/Pilot Implementation (Non-Destructive SQLite)**:
  - Migration `012_rag_knowledge_base` adds `rag_documents`, `rag_chunks`, and `rag_chunks_fts` (SQLite `FTS5` BM25) without breaking SQLite commerce operations.
  - Hybrid retrieval combines `FTS5` BM25 lexical ranking + normalized dense cosine similarity via Reciprocal Rank Fusion (RRF), pre-filtered by `is_active`, `approval_status` (`APPROVED` / `COMING_SOON`, never `DRAFT`/`REJECTED`), and optional `department_slug` / `in_stock`.
  - Environment-driven providers (`AUREN_EMBEDDING_PROVIDER`, `AUREN_CONCIERGE_PROVIDER`, `AUREN_RAG_BACKEND`) allow seamless upgrade to Gemini (`google.genai`) + `pgvector` when credentials and PostgreSQL are provisioned, while running deterministically and auditably offline today.

## 3. Strict Privacy & Safety Boundaries
- Never embed `CustomerMeasurementProfile`, `OrderMeasurementSnapshot`, `Customer`, `CustomerAddress`, `Order`, `Cart`, credentials, or `recovery.db`.
- Only index verified `APPROVED` and `COMING_SOON` product records, `PUBLISHED` non-demo review aggregates/themes, and fit guidance metadata.
- Live stock, prices, and `is_coming_soon` status are always hydrated from authoritative SQL at query time.
