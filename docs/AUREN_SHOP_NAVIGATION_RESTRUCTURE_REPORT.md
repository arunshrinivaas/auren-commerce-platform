# AUREN — Shop Navigation Restructure Report

## 1. Summary

The `/shop` route has been restructured into a two-level hierarchical department browsing experience while preserving the global header navigation (`Header.tsx`), all 100 catalogue products, availability states, search, filters, wishlist, product comparison, shopping concierge, Customised Essentials (`/form`), and Atelier Bespoke (`/bespoke`).

## 2. Two-Level Navigation Architecture

### Level 1 — Main Shop Department Directory (`/shop`)

Implemented in `frontend/app/shop/page.tsx`:

- Displays **5 department cards** (`data-testid="shop-departments-grid"`), each with an editorial photograph, department title, short description, live product count from `fetchCategories()`, and an Explore CTA:
  1. **Clothing** (`clothing`) — 35 items (`/images/editorial/architectural-essentials.jpg`)
  2. **Footwear** (`footwear`) — 10 items (`/images/editorial/everyday-structure.jpg`)
  3. **Accessories** (`accessories`) — 30 items (`/images/products/minimal-leather-belt/front.jpg`)
  4. **Form** (`form`) — 5 items (`/images/concepts/classic-woven-boxer/front.jpg`)
  5. **Rituals** (`rituals`) — 20 items (`/images/concepts/daily-facial-cleanser/front.jpg`)
- Subcategory tabs are **not** rendered at Level 1.
- Includes a secondary `View All 100 Pieces` link (`data-testid="view-all-catalogue-link"`) to `/shop?page=1`.

### Level 2 — Department & Subcategory Browsing (`/shop?department=<slug>`)

Implemented in `frontend/app/shop/page.tsx`:

- **Breadcrumbs** (`data-testid="shop-breadcrumbs"`): `Shop / <Department>` and `Shop / <Department> / <Subcategory>` when a subcategory is selected.
- **Scoped Subcategory Tabs** (`data-testid="department-subcategories"`): Displays `View All (<deptCount>)` (`data-testid="subcategory-view-all"`) and strictly the subcategories belonging to the active department (`data-testid="subcategory-tab-<cat_slug>"`).
- **Form Services Preservation**: When `department=form` is active, a dedicated callout (`data-testid="form-services-callout"`) links to **Customised Essentials** (`/form`) and **Atelier Bespoke** (`/bespoke`).
- **Filters & Grid**: Reuses `ProductFilters` (with `hideCategoryFilter={true}` inside a department) and the responsive `.auren-product-grid` (5 columns at 1920px, 4 at 1440px, 2 at 768px, 1 at 390px).

## 3. Files Changed

- `frontend/app/shop/page.tsx` — Replaced flat `/shop` view with Level 1 Department Directory + Level 2 Department/Subcategory view.
- `frontend/e2e/shop-navigation.spec.ts` — Added 3 Playwright E2E tests verifying Level 1 counts & layout, Level 2 subcategories/breadcrumbs/Form callout/Clothing→Shirts filtering, and 390px mobile zero-overflow.
- `frontend/e2e/shop-visual.spec.ts` — Updated full-grid visual check target from `/shop` to `/shop?department=clothing&category=shirts` (`AUREN Clothing` heading) and queried `grid?.querySelector("img")` for image-bounds verification.

## 4. Verification Results

### TypeScript, ESLint & Production Build

Command: `cd frontend && npx tsc --noEmit && npm run lint && npm run build`

- `tsc --noEmit`: **0 errors**
- `npm run lint`: **0 errors** (4 pre-existing `@next/next/no-img-element` warnings in `ProductGallery.tsx`, `ReviewsAndQuestions.tsx`, and `MediaFrame.tsx`)
- `npm run build`: **Succeeded** (`next build` with Turbopack)

### Visual Screenshot Inspection

- `shop_departments_1440.png` (`1440×900`): All 5 department cards render in a balanced horizontal row with crisp editorial imagery, exact counts (`35 ITEMS`, `10 ITEMS`, `30 ITEMS`, `5 ITEMS`, `20 ITEMS`), and intact header spacing.
- `shop_clothing_1440.png` (`1440×900`): `SHOP / CLOTHING` breadcrumbs, `AUREN Clothing` heading, 7 Clothing subcategory tabs + `VIEW ALL (35)`, size/colour/sort filters, and 4-column product grid render cleanly.
- `shop_departments_390.png` (`390×844`): Mobile stack renders cleanly with zero horizontal overflow.

### Playwright E2E Suite (21/21 Passed)

Command:

```bash
cd frontend && npx playwright test \
  e2e/shop-navigation.spec.ts \
  e2e/shop-visual.spec.ts \
  e2e/full-catalogue-visibility.spec.ts \
  e2e/concierge.spec.ts \
  e2e/fit-size-guidance.spec.ts \
  e2e/wishlist.spec.ts \
  e2e/discovery.spec.ts \
  e2e/product-variant.spec.ts \
  e2e/unified-checkout.spec.ts \
  --reporter=list
```

Result: **21 passed (49.3s)**, **0 failed**, **0 skipped**.
