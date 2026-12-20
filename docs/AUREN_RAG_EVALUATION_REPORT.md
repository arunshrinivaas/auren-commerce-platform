# AUREN — Milestone 6: Grounded RAG & Concierge Evaluation Report

## 1. Evaluation Dataset (`backend/app/commerce/rag/evaluate.py`)
52 representative queries spanning:
- Clothing (12), Footwear (6), Accessories (6), AUREN Form (6), AUREN Rituals (6)
- Fit guidance (4), Reviews (3), Coming Soon provenance (3), Stock/Availability (2), Missing specifications (2), No-result & Safety/Prompt-injection (2)

## 2. Measured Metrics (`cd backend && PYTHONPATH=. .venv/bin/python -m app.commerce.rag.evaluate`)
- **Total Questions**: `52` (`50` retrieval-scored + `2` no-result/safety)
- **Recall@5**: `0.9000` (90.0%)
- **Precision@5**: `0.3767`
- **Mean Reciprocal Rank (MRR)**: `0.9000`
- **Answer Groundedness**: `1.0000` (100.0%)
- **Unsupported Claim Rate**: `0.0000` (0.0%)
- **No-result & Safety Refusal**: `2/2` (100%)
- **Retrieval Latency**: `p50 = 7.0ms`, `p95 = 19.62ms`
- **End-to-End Concierge Latency**: `p50 = 13.46ms`, `p95 = 27.36ms`
- **Token Consumption**: `0` prompt / `0` completion tokens in `deterministic_grounded` mode

## 3. Automated Test Suites
- **Backend Pytest (`cd backend && PYTHONPATH=. .venv/bin/pytest -q`)**: `47 passed, 3 warnings in 33.23s` (including `backend/tests/test_rag_concierge.py`).
- **TypeScript (`cd frontend && npx tsc --noEmit`) & ESLint (`npm run lint`)**: 0 errors.
- **Production Build (`cd frontend && npm run build`)**: Passed cleanly, including `/concierge`.
- **Playwright E2E (`cd frontend && npx playwright test e2e/concierge.spec.ts e2e/fit-size-guidance.spec.ts e2e/wishlist.spec.ts e2e/discovery.spec.ts e2e/product-variant.spec.ts e2e/unified-checkout.spec.ts --reporter=list`)**: `13 passed (51.6s)`.
