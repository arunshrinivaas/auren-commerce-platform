# AUREN — Milestone 4: Recently Viewed & Product Comparison Implementation

## 1. Database & Migration (`011_recently_viewed_and_comparison`)
- **Migration** (`backend/app/commerce/migrations/runner.py`):
  - `recently_viewed_items`: Tracks `(customer_id XOR guest_token, product_id, viewed_at)` with partial unique indexes per owner+product.
  - `comparison_items`: Tracks `(customer_id XOR guest_token, product_id, position, created_at)` with partial unique indexes per owner+product.
- **ORM Models** (`backend/app/commerce/models/discovery.py`, exported in `backend/app/commerce/models/__init__.py`): `RecentlyViewedItem`, `ComparisonItem`.

## 2. Backend Service, Category-Aware Matrix & API
- **Schemas** (`backend/app/commerce/schemas/discovery.py`): `DiscoveryProductOut`, `RecentlyViewedStateOut`, `ComparisonAttributeRowOut`, `ComparisonProductOut`, `ComparisonStateOut`, `DiscoveryMergeOut`.
- **Service** (`backend/app/commerce/services/discovery_service.py`):
  - **Recently Viewed**: Deduplicates by product ID, moves revisited products to the top (`viewed_at`), caps history at `20` items, excludes inactive/draft products, preserves `is_coming_soon`, and supports single-item removal + clear-all.
  - **Product Comparison**: Enforces max `4` items (`400` when exceeded), prevents duplicates idempotently, and builds category-aware specification matrices for `clothing`, `footwear`, `form`, `rituals`, `accessories`, and `mixed` comparisons, returning `"Not specified"` whenever a specification is unverified.
  - **Security & Merge**: Opaque `secrets.token_urlsafe(32)` guest tokens (`X-Discovery-Session` / `auren_discovery_session`), `60 req/60s` guest mutation rate limit (`429`), strict owner isolation, and automatic transactional merge on `/auth/login` and `/auth/register` (`backend/app/commerce/services/account_service.py`), plus `POST /api/v1/discovery/merge`.
- **Router** (`backend/app/commerce/routers/discovery.py`, registered in `backend/app/commerce/routers/__init__.py` & `deps.py`):
  - `GET/POST/DELETE /api/v1/discovery/recently-viewed`
  - `DELETE /api/v1/discovery/recently-viewed/{product_id}`
  - `GET/DELETE /api/v1/discovery/comparison`
  - `POST/DELETE /api/v1/discovery/comparison/items`
  - `POST /api/v1/discovery/merge`

## 3. Frontend Integration
- **BFF & API Client**: `frontend/app/api/commerce/[...path]/route.ts`, `frontend/types/commerce.ts`, `frontend/lib/api-client.ts`.
- **State & Global Tray**: `frontend/context/DiscoveryContext.tsx`, `frontend/hooks/useDiscovery.ts`, `frontend/components/discovery/ComparisonTray.tsx` mounted in `frontend/app/layout.tsx`.
- **Product Card & PDP**:
  - `frontend/components/product/CompareButton.tsx` integrated into `ProductCard.tsx` and `ProductPurchasePanel.tsx`.
  - `ProductDetailView.tsx` records actual PDP visits and renders `RecentlyViewedSection.tsx` with clear-history and per-item remove controls.
- **Dedicated `/compare` Page**: `frontend/app/compare/page.tsx` & `frontend/components/discovery/ComparePageClient.tsx` with responsive horizontal-scrolling table, `Differs` highlighting + `Show differences only` toggle, `Not specified` honesty, and `Coming Soon` / `Sold Out` badges.
