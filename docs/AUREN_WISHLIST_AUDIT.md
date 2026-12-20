# AUREN — Milestone 3: Wishlist & Saved Collections Audit

## 1. Existing Infrastructure Inspected

### Authentication & Guest Identity
- **Customer Auth**: JWT Bearer tokens stored in an `HttpOnly` cookie (`auren_token`) by the Next.js BFF proxy (`frontend/app/api/commerce/[...path]/route.ts`) and validated on FastAPI via `get_optional_customer` and `get_current_customer` (`backend/app/commerce/routers/deps.py`).
- **Guest Cart Pattern**: `Cart` (`backend/app/commerce/models/cart.py`) uses an opaque `session_token` passed via `X-Cart-Session` header and `auren_cart_session` `HttpOnly` cookie, with automatic merge into the authenticated customer's cart during `register_customer` and `authenticate_customer` (`backend/app/commerce/services/account_service.py`).
- **Gap**: No guest or customer wishlist/collection identity exists yet. We will introduce an opaque, high-entropy (`secrets.token_urlsafe(32)`) wishlist guest token carried via `X-Wishlist-Session` / `auren_wishlist_session` (`HttpOnly`, `SameSite=Lax`).

### Customer, Product, Variant & Availability Models
- `Customer` (`backend/app/commerce/models/customer.py`): UUID `id`, `role`, `is_active`.
- `Product` (`backend/app/commerce/models/catalog.py`): UUID `id`, `slug`, `name`, `price_paise`, `is_active`, `approval_status`, `is_coming_soon`, `variants`, `images`, `category`, `department`.
- `ProductVariant`: `stock_quantity` and `is_active` determine `in_stock`; `is_coming_soon` products must remain saveable to wishlists/collections while clearly preserving their `Coming Soon` status and never becoming purchasable.
- Public catalogue visibility requires `is_active == True` and `approval_status == 'APPROVED'`.

### Database Migration & Rate-Limiting Conventions
- Versioned SQLite migrations live in `backend/app/commerce/migrations/runner.py` (currently at `009_fit_and_size_guidance`), wrapped in `BEGIN IMMEDIATE ... COMMIT` and verified with `PRAGMA foreign_key_check` and `PRAGMA integrity_check`.
- In-memory sliding-window rate limiting is already used in `backend/app/commerce/services/review_service.py`; a dedicated rate limiter will protect guest wishlist/collection mutation endpoints.

### Privacy & Measurement Isolation
- `CustomerMeasurementProfile` (`backend/app/commerce/models/privacy.py`) uses AES-256-GCM encryption and `MEASUREMENT_STORAGE` consent. Wishlist and Saved Collections will not touch measurement profiles, encryption keys, or Recovery Agent modules (`backend/app/agents/`, `backend/app/tools/`, `recovery.db`).

### Frontend Storefront Integration Points
- **BFF Proxy** (`frontend/app/api/commerce/[...path]/route.ts`): Needs to forward `auren_wishlist_session` cookie ↔ `X-Wishlist-Session` header alongside `auren_cart_session`.
- **Root Layout & Header** (`frontend/app/layout.tsx`, `frontend/components/layout/Header.tsx`): `WishlistProvider` will sit alongside `CartProvider`, exposing wishlist count and state to `Header.tsx` (desktop + mobile) and product components.
- **Product Card** (`frontend/components/product/ProductCard.tsx`): Currently wraps `MediaFrame` in a `<Link>`. Placing the minimal wishlist toggle button as a sibling overlay at `bottom-2.5 right-2.5` of the image frame avoids nested interactive elements (`<button>` inside `<a>`) and avoids colliding with top-left `New` and top-right `Coming Soon` / `Sold Out` badges.
- **Product Detail Page** (`frontend/components/product/ProductPurchasePanel.tsx`): Supports adding/removing from Wishlist and assigning to Saved Collections for both live and `Coming Soon` products.
