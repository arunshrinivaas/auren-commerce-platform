# AUREN — Grounded Product Knowledge & RAG Architecture

## 1. Current State & Evidence
- **Current state**: **No customer-facing RAG, vector store, embedding pipeline, or AI shopping assistant exists in AUREN.**
- **Evidence**: Repository search across `backend/` and `frontend/` found only the isolated read-only incident investigator (`backend/app/agents/agent.py` + `recovery.db`). Public product discovery relies on SQL `ILIKE` filtering in `backend/app/commerce/services/catalog_service.py`.

---

## 2. Authoritative Boundary: SQL vs. RAG

| Data Domain | Authoritative Source | Rule |
| :--- | :--- | :--- |
| **Price, Discounts, GST, Cart Totals, Order Status** | **SQL (`products`, `product_variants`, `orders`)** | RAG/LLM **never** calculates or states unverified prices or stock. |
| **Stock Availability & `APPROVED` vs. `COMING_SOON`** | **SQL (`catalog_service`, `product_variants`)** | Retrieval & Concierge filter by `is_active = True` and respect `approval_status`. |
| **Customer Measurements & Consent** | **Encrypted SQL (`AES-256-GCM`)** | **Strictly excluded** from embeddings, vector stores, and LLM context. |
| **Materials, Care, Fit Notes, Brand Story, Form/Bespoke Guides, Shipping/Returns FAQs** | **RAG Knowledge Base (`pgvector` + BM25)** | Grounded retrieval with mandatory document/SKU citations. |

---

## 3. RAG Pipeline Design

### 3.1 Document Ingestion & Chunking
- **Sources**:
  1. `products` (`name`, `subtitle`, `description`, `fabric_and_care`, `fit_notes`, `department`, `category`, `approval_status`) — **excluding `DRAFT` and `REJECTED`**.
  2. `form_base_patterns`, `form_fabric_materials`, `bespoke_option_groups` (for Customised Essentials & Atelier Bespoke).
  3. Curated Markdown policy docs (Shipping & Returns, Hygiene Seal Policy for Form Underwear, Rituals usage/storage guidance, Brand Story).
- **Chunking**: Structured per-product semantic documents (`300–500` tokens per chunk, `50`-token overlap for long policy docs) with rich metadata (`doc_type`, `sku_prefix`, `slug`, `department_slug`, `approval_status`, `version_hash`).
- **Expected benefit**: Zero cross-product attribute bleeding; exact metadata pre-filtering.
- **Complexity**: Medium | **Dependencies**: PostgreSQL `pgvector` + ingestion worker.

### 3.2 Embeddings, Vector Store & Hybrid Retrieval
- **Embeddings**: `text-embedding-004` / Gemini Embedding (`768` or `1536` dims) generated asynchronously on catalogue/doc updates.
- **Storage**: **PostgreSQL `pgvector` (HNSW index)** co-located with commerce SQL — eliminates a separate vector database service and enables **single-query metadata + vector + BM25/tsvector hybrid search** (Reciprocal Rank Fusion).
- **Reranking**: Lightweight cross-encoder / LLM reranker over top-20 RRF candidates → top-5 grounded chunks.
- **Citations & Hallucination Prevention**: System prompt enforces strict grounding; every factual claim must cite `[slug]` or `[policy_doc#section]`; if retrieval score < threshold, respond with `"I don't have verified specification data for that"` rather than guessing.

### 3.3 Versioning, Re-Indexing & Evaluation
- **Versioning**: `content_sha256` per document; incremental re-index triggered on `CURATOR`/`ADMIN` product approval or policy doc commit.
- **Evaluation Dataset**: Curated 100-question golden set (fit, fabric, care, Form vs. Bespoke, Rituals, shipping/hygiene policy, `COMING_SOON` provenance) measuring `Recall@5 >= 0.90`, `Precision@5 >= 0.80`, and `0%` fabricated stock/price hallucinations.
- **Risks & Mitigations**: Stale index after price/status change → mitigate by **always hydrating live price, stock, and `is_coming_soon` from SQL at response time**, never from vector metadata.
- **Acceptance Criteria**: `Recall@5 >= 0.90`, `0` `DRAFT` leaks, `0` measurement PII in vector store, TTFT `< 700ms` p50.
