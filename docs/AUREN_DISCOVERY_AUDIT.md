# AUREN — Milestone 4: Recently Viewed & Product Comparison Audit

## 1. Existing Infrastructure Inspected

### Product & Specification Data Reality
- `Product` (`backend/app/commerce/models/catalog.py`) holds `id`, `slug`, `name`, `subtitle`, `description`, `fabric_and_care`, `fit_notes`, `price_paise`, `currency`, `approval_status` (`APPROVED` vs `COMING_SOON`), `is_active`, `department_id`, `category_id`, `variants`, and `images`.
- Extension tables (`product_apparel_specs`, `product_ritual_specs`, `product_object_specs`, `product_fit_guides`) exist in `auren_commerce.db` with `0` rows currently seeded; `fit_service.py` provides deterministic `fit_classification` and `cut_and_fit_notes` per department/category.
- **Implication for Comparison**: Comparison attributes must be derived strictly from verified `Product` fields (`fabric_and_care`, `fit_notes`, `variants`), `fit_service` classifications, and extension spec rows when present. Any unverified field (such as unpopulated `Pattern`, `Sleeve`, `Ingredients`, `Skin/hair suitability`, `Usage instructions`, or `Dimensions`) must honestly display `"Not specified"`.

### Authentication, Guest Identity & Merge Patterns
- Authenticated users use JWT Bearer tokens (`auren_token` HttpOnly cookie in Next.js BFF `frontend/app/api/commerce/[...path]/route.ts`).
- Guest wishlist (`Milestone 3`) uses opaque high-entropy `secrets.token_urlsafe(32)` tokens via `X-Wishlist-Session` / `auren_wishlist_session`.
- For Milestone 4, we will introduce an opaque `X-Discovery-Session` / `auren_discovery_session` (`HttpOnly`, `SameSite=Lax`) guest token for Recently Viewed History and Product Comparison, with automatic guest-to-customer merge on `POST /auth/login` and `POST /auth/register`, plus explicit `POST /api/v1/discovery/merge`.

### Migrations & Frontend Integration Points
- `backend/app/commerce/migrations/runner.py` is currently at `010_wishlist_and_collections`. We will add `011_recently_viewed_and_comparison`.
- `ProductCard.tsx` already has a clean image-overlay slot (`WishlistButton` at `bottom-2.5 right-2.5`); placing a compact `Compare` toggle at `bottom-2.5 left-2.5` (or subtle action) avoids overlapping top badges and avoids nested interactive elements.
- `ProductDetailView.tsx` / `ProductPurchasePanel.tsx` and `/products/[slug]/page.tsx` provide the PDP surface for recording actual visits, toggling comparison, and rendering the `Recently Viewed` shelf.
- A persistent floating `ComparisonTray` in `layout.tsx` (only visible when >= 1 item is selected) links to `/compare`.
