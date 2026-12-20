# AUREN — Final Left-Alignment Audit & Verification Report

**Date:** 2026-12-19  
**Playwright Spec:** [`frontend/e2e/responsive-storefront-alignment.spec.ts`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/e2e/responsive-storefront-alignment.spec.ts)

---

## 1. Root-Cause Diagnosis

Full DOM ancestor walks (`HTML` → `BODY` → `MAIN` → `.auren-container` → `.auren-product-grid`) and `getBoundingClientRect()` / `getComputedStyle()` measurements were executed on both `http://127.0.0.1:3000` and `http://127.0.0.1:3001`:

- `HTML` (`2048px`), `BODY` (`2048px`), and `MAIN` (`2048px`) span the full viewport width with `marginLeft: 0px`, `marginRight: 0px`, `paddingLeft: 0px`, `paddingRight: 0px`.
- `.auren-container` (`max-width: 1760px; margin-inline: auto; padding-inline: var(--auren-gutter)`) centers symmetrically (`marginLeft: 144px`, `marginRight: 144px`, `paddingLeft: 56px`, `paddingRight: 56px` at `2048×1280`).
- `.auren-product-grid` and `[data-testid='shop-departments-grid']` sit at `left: 200px`, `rightGap: 200px` (`width: 1648px`) at `2048×1280`.
- **Conclusion:** Zero unintended left-side offset, hidden sidebar, or asymmetric margin exists in the live CSS/DOM. No speculative CSS changes were introduced.

---

## 2. Bounding-Box Measurements (7 Viewports × 6 Routes)

Tested across `/`, `/shop`, `/shop?department=footwear`, `/shop?department=accessories`, `/shop?department=rituals`, and `/shop?department=clothing`:

| Viewport | `innerWidth` | `scrollWidth` | Container L / R (px) | Grid L / R (px) | Overflow | Asymmetry |
|---|---:|---:|---|---|---|---:|
| `2048 × 1280` | 2048 | 2048 | 144 / 144 | 200 / 200 | No | `0 px` |
| `1920 × 1080` | 1920 | 1920 | 80 / 80 | 136 / 136 | No | `0 px` |
| `1536 × 900` | 1536 | 1536 | 0 / 0 | 46 / 46 | No | `0 px` |
| `1440 × 900` | 1440 | 1440 | 0 / 0 | 43 / 43 | No | `0 px` |
| `1024 × 768` | 1024 | 1024 | 0 / 0 | 31 / 31 | No | `0 px` |
| `768 × 1024` | 768 | 768 | 0 / 0 | 23 / 23 | No | `0 px` |
| `390 × 844` | 390 | 390 | 0 / 0 | 16 / 16 | No | `0 px` |

---

## 3. Regression & Build Verification

- **Playwright (`e2e/responsive-storefront-alignment.spec.ts`):** **9 passed (46.8s)**.
- **TypeScript & ESLint:** `npx tsc --noEmit && npm run lint` → **0 errors** (`13` pre-existing warnings).
- **Screenshots:**
  - [`layout_verified_footwear_2048x1280.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/layout_verified_footwear_2048x1280.png)
  - [`layout_verified_footwear_1536x900.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/layout_verified_footwear_1536x900.png)
  - [`layout_verified_footwear_1440x900.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/layout_verified_footwear_1440x900.png)
  - [`layout_verified_footwear_768x1024.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/layout_verified_footwear_768x1024.png)
  - [`layout_verified_footwear_390x844.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/layout_verified_footwear_390x844.png)
