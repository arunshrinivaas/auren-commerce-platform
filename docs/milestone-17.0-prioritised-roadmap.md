# AUREN — Milestone 17.0 Prioritised Roadmap

## 1. Findings Classification

| ID | Priority | Finding | Affected Modules |
|---|---|---|---|
| `M17-01` | **P1** | Add `"Ready to Ship (In Stock)"` quick filter across `/shop` and `/category/[slug]` | `backend/app/commerce/routers/catalog.py`, `frontend/app/shop/page.tsx`, `frontend/components/product/ProductFilters.tsx` |
| `M17-02` | **P2** | Add post-delivery `"Leave a Review"` CTA in `/account/orders` for `DELIVERED` orders | `frontend/app/account/orders/page.tsx`, `frontend/app/products/[slug]/page.tsx` |
| `M17-03` | **P2** | Add RTW order cancellation / return-request workflow for `CONFIRMED` / `DELIVERED` orders | `backend/app/commerce/routers/checkout.py`, `order_service.py`, `frontend/app/orders/[orderNumber]/page.tsx` |
| `M17-04` | **P2** | Unify `/concierge` conversation history with `UnifiedAurenAssistant` session state | `frontend/components/concierge/ConciergeClient.tsx`, `UnifiedAurenAssistant.tsx` |
| `M17-05` | **P1** | Progressive image completion for the `67` `COMING_SOON` SKUs (13 Clothing first) | `docs/milestone-16.1-image-completion-backlog.md`, `product_images` |
| `M17-06` | **P3** | Surface `/bespoke` entry point more clearly from Clothing/Form category headers | `frontend/app/shop/page.tsx` |

## 2. Recommended Milestone Sequence

### Milestone 17.1 — Merchandising Clarity & Post-Purchase Loop (Recommended Next)
- **Scope**: `M17-01` (`"Ready to Ship"` filter on `/shop` & `/category/[slug]`), `M17-02` (`"Leave a Review"` CTA on `/account/orders`), and `M17-03` (bounded RTW order cancellation / return request with stock restoration on pre-shipment cancel).
- **Dependencies**: None (100% free-stack SQLite).
- **Acceptance Criteria**: Shoppers can filter to the `10` in-stock products in 1 click; authenticated customers can request cancellation/return on their own orders only; delivered orders link directly to product review submission; all backend/Playwright tests pass.
- **Estimated Complexity**: Medium (2–3 days).

### Milestone 17.2 — Unified Assistant Session & Catalogue Visual Expansion
- **Scope**: `M17-04` (shared session continuity between `/concierge` and `UnifiedAurenAssistant`) and `M17-05` (batch imagery for `13` Clothing `COMING_SOON` SKUs when image quota is available).
- **Dependencies**: Image generation quota for `M17-05`.
- **Estimated Complexity**: Low–Medium (1–2 days + image batches).
