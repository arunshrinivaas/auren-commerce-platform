# AUREN — Milestone 6: Grounded RAG & AI Shopping Concierge Implementation

## 1. Retrieval Data Model (`012_rag_knowledge_base`)
- **Migration** (`backend/app/commerce/migrations/runner.py`) & **ORM Models** (`backend/app/commerce/models/rag.py`):
  - `rag_documents`: Tracks `source_table`, `source_id`, `product_slug`, `doc_type`, `department_slug`, `category_slug`, `approval_status`, `content_sha256`, `source_updated_at`, `indexed_at`, `is_active`.
  - `rag_chunks`: Stores chunked text, metadata JSON, dense vector embedding (`embedding_json`, `embedding_provider`, `embedding_model`, `embedding_dim`), and `token_estimate`.
  - `rag_chunks_fts`: SQLite `FTS5` virtual table (`porter unicode61`) for BM25 lexical ranking.
- **PostgreSQL + pgvector Upgrade Path**: Configured via environment variables (`AUREN_RAG_BACKEND`, `AUREN_EMBEDDING_PROVIDER`, `AUREN_CONCIERGE_PROVIDER`, `GEMINI_API_KEY`).

## 2. Retrieval Pipeline (`backend/app/commerce/rag/`)
- **Providers** (`providers.py`): Supports `gemini` (`google.genai`) when configured or deterministic 256-dim normalized feature-hashed + character-trigram + domain-synonym vectors (`local_hash`) offline.
- **Indexer** (`indexer.py`): Normalizes verified `APPROVED` and `COMING_SOON` products into `product_overview`, `product_material_care`, `product_fit_sizing`, and non-demo `PUBLISHED` `product_reviews` chunks. Uses `content_sha256` for incremental updates and removes documents for deleted or `DRAFT`/`REJECTED` products.
- **Hybrid Retriever** (`retriever.py`): Combines `FTS5` BM25 + semantic cosine similarity via Reciprocal Rank Fusion (RRF), pre-filtered by `approval_status`, `department_slug`, and live SQL `in_stock` status, with a semantic relevance threshold (`sim >= 0.28` when no lexical match exists).

## 3. Read-Only Shopping Concierge (`tools.py`, `concierge.py`, `routers/concierge.py`)
- **7 Deterministic Tools**: `search_products`, `get_product_details`, `get_product_availability`, `get_product_fit_guidance`, `compare_products`, `get_published_review_insights`, `get_related_products`.
- **API Endpoints**:
  - `GET /api/v1/concierge/status`
  - `POST /api/v1/concierge/chat` (rate-limited `30 req/60s` per IP)
  - `POST /api/v1/concierge/reindex` (`ADMIN` / `CURATOR` only)
- **Frontend UI**: `/concierge` (`frontend/app/concierge/page.tsx`, `frontend/components/concierge/ConciergeClient.tsx`) with department/stock filters, grounded product cards, live `Coming Soon` / `Sold Out` badges, and expandable evidence inspection.
