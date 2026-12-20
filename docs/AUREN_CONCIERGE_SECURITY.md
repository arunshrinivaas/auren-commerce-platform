# AUREN — Milestone 6: Concierge Security & Privacy Architecture

## 1. Strict Data Isolation
- **Excluded Tables**: `CustomerMeasurementProfile`, `OrderMeasurementSnapshot`, `Customer`, `CustomerAddress`, `Order`, `Cart`, `ConsentAuditLog`, `MeasurementAccessLog`, and `recovery.db` are **never** indexed, embedded, or queried by the Concierge.
- **Unpublished Product Exclusion**: `indexer.py` filters `Product.is_active == True` and `Product.approval_status IN ('APPROVED', 'COMING_SOON')`. `DRAFT` and `REJECTED` products are excluded and purged if previously indexed (verified in `test_rag_incremental_indexing_and_draft_exclusion`).

## 2. Prompt Injection & Untrusted Content Controls
- **Input Guard (`backend/app/commerce/rag/safety.py`)**: `detect_unsafe_intent()` rejects prompt-injection attempts (`ignore previous instructions`), secret/system-prompt extraction, customer measurement/PII extraction, and autonomous checkout/payment requests before any tool executes.
- **Untrusted Retrieval Sanitization**: `sanitize_untrusted_text()` strips control/system markers from retrieved product descriptions and reviews before LLM formatting.
- **Pydantic Tool Validation**: Every tool (`SearchProductsArgs`, `ProductSlugArgs`, `CompareProductsArgs`) validates input types and bounds strictly.

## 3. Authorization, Rate Limiting & Read-Only Boundary
- `POST /api/v1/concierge/chat` is strictly read-only (zero mutations to carts, orders, payments, or customer records) and rate-limited (`30 req/60s` per client IP).
- `POST /api/v1/concierge/reindex` enforces `require_roles("ADMIN", "CURATOR")`, returning `403 Forbidden` for customers.
