# AUREN — Milestone 7.1: RAG Retrieval Quality Implementation

## 1. Changes Implemented (`backend/app/commerce/rag/retriever.py`)
1. **Deterministic Query Intent Classification (`classify_query_intent`)**:
   - Classifies incoming queries into `product_reviews`, `product_fit_sizing`, `product_material_care`, or `product_overview`, plus `is_comparison` detection.
   - Stops stopword noise (`_STOPWORDS`) from polluting FTS5 `OR` queries via `_extract_meaningful_terms`.
2. **Weighted RRF & Tuned Rank Constant**:
   - Tuned `rrf_k = 40.0` (from `60.0`) with asymmetric modality weights `w_bm25 = 1.25` and `w_sem = 0.85` to favor exact lexical product/material matches while preserving semantic recall.
3. **Lightweight Reranking Stage**:
   - Exact slug/name phrase match boost (`+0.08`)
   - Meaningful query-term coverage ratio across `title + content` (`+0.03 * coverage`)
   - Intent-aligned `doc_type` boost (`+0.015`)
   - Strong semantic cosine bonus (`+0.01 * sim` when `sim >= 0.30`)
4. **Adaptive Relative Score Cutoff & Semantic Threshold**:
   - Raised semantic-only floor (when `cid not in fts_ranks`) to `sim >= 0.34`.
   - For non-comparison queries with a strong top hit (`top_score >= 0.09`), prunes trailing candidates below `0.55 * top_score` to eliminate weak false positives.

## 2. Preserved Guarantees
- No database migration or schema changes; `rag_documents` / `rag_chunks` traceability preserved (`source_table`, `source_id`, `chunk_id`).
- SQL remains authoritative for live prices, stock, and `COMING_SOON` provenance.
- Zero personal measurements or `DRAFT`/`REJECTED` products in retrieval.
