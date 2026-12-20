# AUREN — Storefront Catalogue Visibility & Layout Audit

**Date:** 2026-12-19  
**Mode:** Phase 1 Read-Only Investigation

---

## 1. SQLite Catalogue Distribution (Verified)

All `100` active products exist in `backend/auren_commerce.db` across all 5 departments:

| Department | Slug | `APPROVED` (Ready to Ship) | `COMING_SOON` (By Enquiry) | Total Active |
|---|---|---:|---:|---:|
| AUREN Clothing | `clothing` | 10 | 25 | 35 |
| AUREN Accessories | `accessories` | 0 | 30 | 30 |
| AUREN Rituals | `rituals` | 0 | 20 | 20 |
| AUREN Footwear | `footwear` | 0 | 10 | 10 |
| AUREN Form | `form` | 0 | 5 | 5 |
| **Total** | | **10** | **90** | **100** |

FastAPI endpoints (`GET /api/v1/products?department=...` and `GET /api/v1/categories`) return the exact same counts (`35`, `30`, `20`, `10`, `5`), and `ready_to_ship=true` returns `10`.

---

## 2. Catalogue Visibility Root Causes

1. **`/category/[slug]` fails (HTTP 404) or undercounts for department slugs:**
   - `frontend/app/category/[slug]/page.tsx` only checks `categories.find((c) => c.slug === slug)` and invokes `notFound()` when no category matches.
   - Visiting `/category/footwear`, `/category/rituals`, `/category/clothing`, or `/category/form` returns **HTTP 404**.
   - Visiting `/category/accessories` matches a legacy subcategory (`accessories` under `AUREN Clothing`) and displays only **5** items instead of the **30** items in `AUREN Accessories`.
2. **Silent fallback to `0` on `/shop` Level 1 when backend is unreachable:**
   - `frontend/app/shop/page.tsx` Level 1 (`!hasQueryOrFilters`) calls `fetchCategories().catch(() => [])`, silently displaying `0 items` across all 5 department cards if the backend is unavailable rather than surfacing an error banner.
   - Reproduced on the stale server on port `3000`, where `/shop?department=footwear` rendered `VIEW ALL (0)` / `0 PRODUCTS` while client-side `StylistRecommendationSection` loaded after the backend started.
3. **Fallback `MediaFrame` badge overlap on missing-image cards:**
   - Observed at `1536×900` on `/shop?department=footwear`: on `Editorial Plate` fallback cards (`MediaFrame.tsx`), the top-right `By Enquiry` badge (`ProductCard.tsx`) overlaps `EDITORIAL PLATE`, and the bottom `Compare` / `Wishlist` buttons overlap `FORM. FUNCTION.` and `3:4`.

---

## 3. Horizontal Layout Alignment Investigation

- Measured `frontend` (`port 3001`) at `1440×900`, `1536×900`, and `1920×1080` across `/`, `/shop`, `/shop?department=footwear`, and `/products/minimal-leather-sandal`:
  - `overflowX: false` at all three widths (`scrollWidth === innerWidth`).
  - `.auren-container` (`max-width: 1760px; margin-inline: auto; padding-inline: var(--auren-gutter)`) centers evenly (`left: 0, right: 0` with `46.08px` symmetric gutters at `1536px`; `left: 80, right: 80` at `1920px`).
  - `.auren-container-editorial` (`max-width: 1440px`) on `/account` is centered (`left: 48, right: 48` at `1536px`).
- **Minor alignment improvement:** Ensure `main` in `frontend/app/layout.tsx` explicitly carries `w-full` and `MediaFrame` fallback header/footer labels do not collide with `ProductCard` overlay badges/buttons.
