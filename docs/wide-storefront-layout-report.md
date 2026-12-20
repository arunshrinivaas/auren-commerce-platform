# AUREN — Wide Desktop Storefront Layout Upgrade Report

**Date:** 2026-12-19  
**Machine-Readable Results:** [`docs/wide-storefront-layout-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/wide-storefront-layout-results.json)  
**Playwright Spec:** [`frontend/e2e/responsive-storefront-alignment.spec.ts`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/e2e/responsive-storefront-alignment.spec.ts)

---

## 1. CSS Changes ([`frontend/app/globals.css`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/globals.css))

- Replaced `--auren-gutter: clamp(1rem, 3vw, 3.5rem)` with `--auren-gutter: clamp(16px, 2.25vw, 48px)`.
- Removed the `1760px` / `1440px` max-width constraints on `.auren-container` and `.auren-container-editorial` (`width: 100%; max-width: none; margin-inline: auto; padding-inline: var(--auren-gutter);`) so Header, Main, Filters, Product Grids, PDP, and Footer align to the same fluid full-viewport gutters.
- Added `@media (min-width: 2048px) { .auren-product-grid { grid-template-columns: repeat(6, minmax(0, 1fr)); } }` so ultra-wide displays (`2048px`–`2560px`) use 6 balanced columns instead of oversized cards.

---

## 2. Measured Bounding Boxes Across 9 Viewports

| Viewport | Gutter L / R (px) | Container Width (px) | Grid Width (px) | Grid Columns | Asymmetry | Overflow |
|---|---:|---:|---:|---:|---:|---|
| `2560 × 1440` | 48 / 48 | 2560 | 2464 | 6 | `0 px` | No |
| `2048 × 1280` | 46 / 46 | 2048 | 1956 | 6 | `0 px` | No |
| `1920 × 1080` | 43 / 43 | 1920 | 1834 | 5 | `0 px` | No |
| `1536 × 900` | 35 / 35 | 1536 | 1467 | 5 | `0 px` | No |
| `1440 × 900` | 32 / 32 | 1440 | 1375 | 4 | `0 px` | No |
| `1024 × 768` | 23 / 23 | 1024 | 978 | 3 | `0 px` | No |
| `768 × 1024` | 17 / 17 | 768 | 733 | 2 | `0 px` | No |
| `390 × 844` | 16 / 16 | 390 | 358 | 1 | `0 px` | No |
| `375 × 812` | 16 / 16 | 375 | 343 | 1 | `0 px` | No |

---

## 3. Verification & Regression Results

- **Playwright (`responsive-storefront-alignment.spec.ts` + `storefront-visibility-and-layout.spec.ts`):** **14 passed (2.9m)** across all 10 viewports (`2560×1440` down to `375×812`) and all 8 routes.
- **TypeScript & ESLint:** `npx tsc --noEmit && npm run lint` → **0 errors** (`13` pre-existing warnings).
- **2560×1440 Visual Screenshots:**
  - Homepage: [`wide_after_2560_home.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/wide_after_2560_home.png)
  - Footwear: [`wide_after_2560_footwear.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/wide_after_2560_footwear.png)
  - PDP: [`wide_after_2560_pdp.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/wide_after_2560_pdp.png)
