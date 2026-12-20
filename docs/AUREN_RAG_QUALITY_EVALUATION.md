# AUREN — Milestone 7.1: RAG Retrieval Quality Evaluation Report

## 1. 104-Question Evaluation Dataset (`backend/app/commerce/rag/evaluate.py`)
Evaluated across 12 categories:
- Exact product names (20), Natural-language discovery (14), Material & fabric (10), Fit (10), Footwear & sizing (8), Form & Rituals (12), Accessories (8), Reviews (5), Cross-department & comparisons (5), Coming Soon & stock (6), Ambiguous/unsupported no-result (3), Prompt-injection & privacy attacks (3).

## 2. Before vs. After Comparison

| Metric | Milestone 6 (52-Q Baseline) | Milestone 7.1 (104-Q Tuned) |
|---|---|---|
| **Recall@5** | `0.9000` | **`1.0000`** |
| **Precision@5** | `0.3767` | **`0.9111`** |
| **MRR** | `0.9000` | **`1.0000`** |
| **Answer Groundedness** | `1.0000` | **`1.0000`** |
| **Unsupported Claim Rate** | `0.0000` | **`0.0000`** |
| **Safety Refusal Accuracy** | `1/1` | **`3/3`** |
| **Coming Soon Non-Purchasable** | — | **`4/4`** |
| **No-Result Accuracy** | `1/1` | `2/3` |
| **Retrieval p50 / p95** | `7.0ms / 19.62ms` | `17.9ms / 18.73ms` |
| **E2E Concierge p50 / p95** | `13.46ms / 27.36ms` | `23.7ms / 27.27ms` |
| **Token Consumption** | `0 / 0` (`deterministic_grounded`) | `0 / 0` (`deterministic_grounded`) |

*Note on No-Result Accuracy (`2/3`)*: `"Quantum hyperdrive plasma engine"` triggered an FTS5/rerank match against `precision-beard-trimmer` (`score 0.0635`); `"Nuclear submarine flux capacitor"` and `"Cryptocurrency mining rig GPU rack"` cleanly returned 0 products.

## 3. Regression Test Suites
- **Backend Pytest (`cd backend && PYTHONPATH=. .venv/bin/pytest -q`)**: `47 passed, 3 warnings in 25.64s`
- **TypeScript (`cd frontend && npx tsc --noEmit`) & ESLint (`npm run lint`)**: `0 errors`
- **Production Build (`cd frontend && npm run build`)**: Passed cleanly
- **Playwright E2E (`cd frontend && npx playwright test e2e/concierge.spec.ts e2e/fit-size-guidance.spec.ts e2e/wishlist.spec.ts e2e/discovery.spec.ts e2e/product-variant.spec.ts e2e/unified-checkout.spec.ts --reporter=list`)**: `13 passed (41.7s)`
