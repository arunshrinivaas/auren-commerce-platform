# AUREN — Milestone 3: Wishlist & Saved Collections Implementation

## 1. Architecture Overview

### Database & Migration (`010_wishlist_and_collections`)
- **Migration** (`backend/app/commerce/migrations/runner.py`):
  - `saved_collections`: `id`, `customer_id` (`FK -> customers.id`, `ON DELETE CASCADE`), `guest_token`, `name`, `is_default`, `created_at`, `updated_at`, with `ck_saved_collections_owner_xor` (`customer_id IS NOT NULL XOR guest_token IS NOT NULL`) and partial unique indexes enforcing a single default `Wishlist` per owner and case-insensitive unique collection names per owner.
  - `saved_collection_items`: `id`, `collection_id` (`FK -> saved_collections.id`, `ON DELETE CASCADE`), `product_id` (`FK -> products.id`, `ON DELETE CASCADE`), `created_at`, with `uq_saved_collection_items_prod` preventing duplicate products per collection.
- **ORM Models** (`backend/app/commerce/models/wishlist.py`, exported in `backend/app/commerce/models/__init__.py`): `SavedCollection`, `SavedCollectionItem`.

### Backend Service, Security & API
- **Schemas** (`backend/app/commerce/schemas/wishlist.py`): `WishlistProductOut`, `SavedCollectionOut`, `WishlistStateOut`, `WishlistCountOut`, `WishlistItemMutateIn`, `CollectionCreateIn`, `CollectionUpdateIn`, `WishlistMergeOut`.
- **Service** (`backend/app/commerce/services/wishlist_service.py`):
  - **Opaque Guest Identity**: High-entropy `secrets.token_urlsafe(32)` tokens validated by regex (`^[A-Za-z0-9_-]{24,128}$`) to prevent enumeration.
  - **Rate Limiting**: Sliding-window rate limit (`60` requests / `60s` per guest token or client IP) returning `429 Too Many Requests`.
  - **Ownership & Product Validation**: Every collection lookup filters by `customer_id` or `guest_token`; only active `APPROVED` or `COMING_SOON` products can be saved, preserving `is_coming_soon` and live `in_stock` status.
  - **Guest-to-Customer Merge**: Automatic transactional merge during `register_customer` and `authenticate_customer` (`backend/app/commerce/services/account_service.py`), plus explicit `POST /api/v1/wishlist/merge`.
- **Router** (`backend/app/commerce/routers/wishlist.py`, registered in `backend/app/commerce/routers/__init__.py`):
  - `GET /api/v1/wishlist`
  - `GET /api/v1/wishlist/count`
  - `POST /api/v1/wishlist/items`
  - `DELETE /api/v1/wishlist/items/{product_id}`
  - `POST /api/v1/wishlist/collections`
  - `PATCH /api/v1/wishlist/collections/{collection_id}`
  - `DELETE /api/v1/wishlist/collections/{collection_id}`
  - `POST /api/v1/wishlist/collections/{collection_id}/items`
  - `DELETE /api/v1/wishlist/collections/{collection_id}/items/{product_id}`
  - `POST /api/v1/wishlist/merge`

### Frontend Integration
- **BFF Proxy** (`frontend/app/api/commerce/[...path]/route.ts`): Forwards `auren_wishlist_session` `HttpOnly` cookie ↔ `X-Wishlist-Session` header.
- **Types & API Client**: `frontend/types/commerce.ts` and `frontend/lib/api-client.ts`.
- **State Provider**: `frontend/context/WishlistContext.tsx` & `frontend/hooks/useWishlist.ts`, mounted in `frontend/app/layout.tsx`, listening to `auren:auth-changed` dispatched by `frontend/app/account/page.tsx`.
- **UI Controls**:
  - `frontend/components/product/WishlistButton.tsx` integrated into `ProductCard.tsx` (covering Shop, New Arrivals, all 5 departments, and collections) and `ProductPurchasePanel.tsx` (PDP).
  - `frontend/components/layout/Header.tsx`: Live wishlist count (`data-testid="header-wishlist-count"`) in desktop and mobile navigation.
  - `frontend/app/wishlist/page.tsx` & `frontend/components/wishlist/WishlistPageClient.tsx`: Dedicated `/wishlist` experience with collection CRUD, item movement/removal, Coming Soon/Sold Out badges, guest sync banner, and empty/loading/error states.
