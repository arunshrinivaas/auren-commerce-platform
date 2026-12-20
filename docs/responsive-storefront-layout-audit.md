# AUREN — Responsive Storefront Layout Audit

**Date:** 2026-12-19  
**Mode:** Read-Only Diagnosis & Playwright Bounding-Box Measurement

---

## 1. Layout Hierarchy & CSS Inspection

Inspected:
- `frontend/app/layout.tsx`: `body` (`flex min-h-full flex-col bg-[#F7F6F3] text-[#252522] antialiased`) wraps `<Header />`, `<main className="flex-1 w-full">`, and `<Footer />`.
- `frontend/app/globals.css`:
  - `--auren-gutter: clamp(1rem, 3vw, 3.5rem);` (`16px` on mobile up to `56px` on large desktop).
  - `.auren-container`: `width: 100%; max-width: 1760px; margin-inline: auto; padding-inline: var(--auren-gutter);`
  - `.auren-container-editorial`: `width: 100%; max-width: 1440px; margin-inline: auto; padding-inline: var(--auren-gutter);`
  - `.auren-product-grid`: 1 col (`<400px`), 2 cols (`>=400px`), 3 cols (`>=900px`), 4 cols (`>=1200px`), 5 cols (`>=1536px`).
- `frontend/components/layout/Header.tsx` & `Header.module.css`, `Footer.tsx`, `frontend/app/page.tsx`, `frontend/app/shop/page.tsx`, `frontend/components/product/ProductDetailView.tsx`:
  - **No reserved sidebar offset**, **no `100vw` + padding**, **no `translate-x-*`**, and **no asymmetric left margin** exist on any top-level storefront shell.
  - All `Header`, `main`, and `Footer` containers share `.auren-container` (`1760px` max-width, `margin-inline: auto`), while `/account` and `/contact` use `.auren-container-editorial` (`1440px` max-width, `margin-inline: auto`).

---

## 2. Playwright Bounding-Box Measurements

Measured on `http://127.0.0.1:3001` across all 9 requested viewports and all 8 requested routes (`/`, `/shop`, `/shop?department=clothing`, `/shop?department=footwear`, `/shop?department=accessories`, `/shop?department=rituals`, `/shop?department=form`, `/products/minimal-leather-sandal`):

| Viewport | `innerWidth` | `scrollWidth` | `header` L / R (px) | `mainC` L / R (px) | `grid` L / R (px) | `footer` L / R (px) | `|L - R|` max |
|---|---:|---:|---|---|---|---|---:|
| `2048 × 1280` | 2048 | 2048 | 144 / 144 | 144 / 144 | 200 / 200 | 144 / 144 | `0 px` |
| `1920 × 1080` | 1920 | 1920 | 80 / 80 | 80 / 80 | 136 / 136 | 80 / 80 | `0 px` |
| `1600 × 900` | 1600 | 1600 | 0 / 0 | 0 / 0 | 48 / 48 | 0 / 0 | `0 px` |
| `1440 × 900` | 1440 | 1440 | 0 / 0 | 0 / 0 | 43 / 43 | 0 / 0 | `0 px` |
| `1366 × 768` | 1366 | 1366 | 0 / 0 | 0 / 0 | 41 / 41 | 0 / 0 | `0 px` |
| `1024 × 768` | 1024 | 1024 | 0 / 0 | 0 / 0 | 31 / 31 | 0 / 0 | `0 px` |
| `768 × 1024` | 768 | 768 | 0 / 0 | 0 / 0 | 23 / 23 | 0 / 0 | `0 px` |
| `390 × 844` | 390 | 390 | 0 / 0 | 0 / 0 | 16 / 16 | 0 / 0 | `0 px` |
| `375 × 812` | 375 | 375 | 0 / 0 | 0 / 0 | 16 / 16 | 0 / 0 | `0 px` |

*(Additional routes verified at `2048×1280`: `/account` `304 / 304` `w=1440`; `/collections`, `/form`, `/bespoke`, `/our-story` `144 / 144` `w=1760`.)*

---

## 3. Conclusion

Every route and viewport satisfies `leftMargin === rightMargin` (`0 px` asymmetry) and `scrollWidth === innerWidth` (`0` horizontal overflow). No speculative CSS override is warranted; the layout contract is locked in via permanent Playwright regression coverage in `frontend/e2e/responsive-storefront-alignment.spec.ts`.
