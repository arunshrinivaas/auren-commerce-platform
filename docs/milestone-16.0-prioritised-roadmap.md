# AUREN — Milestone 16.0 Prioritised Roadmap

## 1. Prioritised Issue Backlog

| Issue ID | Area | Summary | Priority | Dependencies | Est. Effort |
|---|---|---|---|---|---|
| `CI-01` | Commerce Security | Add customer/guest-token ownership check to `GET /api/v1/orders/{order_number}` | **P0** | Update `/orders/[orderNumber]` client fetch | 1 day |
| `SF-01` / `AI-02` | Storefront & AI UX | Fix floating `AUREN ASSISTANT` overlap on mobile PDP & desktop cards/CTAs | **P1** | None | 0.5 day |
| `SF-02` | Catalogue Authenticity | Remove internal `"Proposed Concept"` copy from `COMING_SOON` product subtitles/descriptions | **P1** | Copy review | 0.5–1 day |
| `AI-01` | AI Experience | Unify `/concierge` and `AUREN ASSISTANT` drawer into one coherent entry point | **P1** | Preserve `/concierge` tests | 1–1.5 days |
| `CI-03` | Merchandising | Add clear `"In Stock / Ready to Ship"` default/quick filter in `/shop` & `/category/[slug]` | **P1** | None | 0.5 day |
| `CI-02` | Product Imagery | Generate/source missing imagery for the `67` products without `product_images` | **P1** | Image quota / photography | Phased |
| `SF-03` | Perceived Performance | Replace plain-text `LOADING...` states on `/cart`, `/account`, `/wishlist`, `/compare` with editorial skeletons | **P2** | None | 1 day |
| `AI-03` | AI Discovery | Add natural-language discovery hint in `/shop` search bar | **P2** | `AI-01` | 0.5–1 day |
| `CI-04` | Customer Trust | Add post-delivery `"Leave a Review"` CTA in `/account/orders` (keeping synthetic reviews excluded) | **P2** | None | 0.5 day |
| `SF-04` | Checkout UX | Add empty-bag guard state on `/checkout` when `item_count === 0` | **P3** | None | 0.25 day |

## 2. Recommended Next Implementation Milestone

**Milestone 16.1 — Storefront Polish, Order Privacy & Unified Assistant UX** (Free-Stack, No New Infrastructure):
1. Resolve **`CI-01`** (`P0`): Enforce customer ownership / signed guest receipt token on `GET /api/v1/orders/{order_number}`.
2. Resolve **`SF-01` / `AI-02`** (`P1`): Fix `AUREN ASSISTANT` mobile/PDP overlap.
3. Resolve **`SF-02`** (`P1`): Clean `"Proposed Concept"` copy from `COMING_SOON` product text.
4. Resolve **`CI-03`** (`P1`): Add `"Ready to Ship"` quick filter on `/shop` and `/category/[slug]`.
5. Resolve **`SF-03`** & **`SF-04`** (`P2`/`P3`): Editorial loading skeletons and empty-bag `/checkout` guard.
