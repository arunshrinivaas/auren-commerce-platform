# AUREN — Milestone 7.1: RAG Retrieval Quality Audit

## 1. Baseline Diagnostic Findings (52-Question Dataset)
- **Baseline Metrics**: `Recall@5 = 0.9000`, `Precision@5 = 0.3767`, `MRR = 0.9000`, `Answer Groundedness = 1.0000`, `Unsupported Claim Rate = 0.0000`.
- **Root Causes of Recall@5 Misses (5 misses)**:
  1. 4 queries in the initial 52-question set referenced non-existent slugs (`heavyweight-supima-tee`, `merino-knit-polo`, `cashmere-blend-cardigan` instead of the actual DB products `heavyweight-jersey-tee`, `cashmere-blend-polo-knit`, `fine-merino-cardigan`).
  2. 1 genuine miss (`Minimal Leather Belt`): exact slug match boost (`+0.03`) was outweighed by two generic RRF hits (`0.0327`) without phrase/name reranking.
- **Root Causes of Low Precision@5 (`0.3767`)**:
  1. **No relative score cutoff**: When a query matched a specific product strongly (`score ~0.068`), weak `OR`-term BM25 matches for unrelated products (`score ~0.033`, <50% of top score) were still returned in top-5.
  2. **No query intent classification**: Fit, material, review, and comparison queries did not boost matching `doc_type` chunks (`product_fit_sizing`, `product_material_care`, `product_reviews`).
  3. **Equal BM25/dense weights & `rrf_k=60`**: Flattened rank differences and lacked a lightweight lexical-phrase + exact-title reranking stage.

## 2. Planned Improvements
1. **Deterministic Query Intent & Department Classification** (`classify_query_intent`): Maps queries to `doc_type` preference (`fit`, `material`, `review`, `overview`) and infers `department_slug` when unambiguously stated (e.g. `footwear`, `rituals`, `form`, `accessories`, `clothing`) while allowing cross-department queries when unspecified.
2. **Weighted RRF (`rrf_k=40`, `w_bm25=1.25`, `w_dense=0.85`)**: Increases separation among top lexical/semantic matches.
3. **Lightweight Reranking Stage**: Scores exact product-name/slug phrase matches, multi-term coverage ratio, and intent-matching `doc_type` alignment.
4. **Adaptive Relative Score Cutoff**: When a strong top hit exists (`top_score >= 0.075`), prunes trailing candidates below `0.52 * top_score` (and enforces strict no-result thresholds for unsupported queries).
