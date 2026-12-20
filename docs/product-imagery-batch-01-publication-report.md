# AUREN — BATCH-01 Controlled Catalogue Image Publication Report

**Date:** 2026-12-19  
**Publication Plan:** [`docs/product-imagery-batch-01-publication-plan.md`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-01-publication-plan.md)  
**Machine-Readable Results:** [`docs/product-imagery-batch-01-publication-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-01-publication-results.json)  
**Database Backup:** [`backend/backups/auren_commerce_pre_batch01_pub_20261219_125358.db`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/backups/auren_commerce_pre_batch01_pub_20261219_125358.db) (`PRAGMA integrity_check = ok`)

---

## 1. Publication Summary

- **Published:** `7 / 7` QA-approved `BATCH-01` primary images inserted in a single atomic SQLAlchemy async transaction (`AsyncSessionLocal`).
- **Excluded:** `fine-merino-scarf` (`AUR-AC-003-CHA-OS`) was explicitly excluded and remains `GENERATED_PENDING_REVIEW` with `0` `product_images` rows (`primary_image = null`).
- **Preserved:** All `50` existing non-concept RTW rows and `23` existing concept rows remain intact; `products`, `product_variants`, stock, pricing, availability, and reviews were not modified; `BATCH-02` was not started.

---

## 2. Database Counts Before vs. After

| Metric | Before | Delta | After |
|---|---:|---:|---:|
| `products` | 100 | 0 | 100 |
| `product_variants` | 536 | 0 | 536 |
| `product_images` (total) | 73 | +7 | 80 |
| `product_images` (non-concept / approved RTW) | 50 | 0 | 50 |
| `product_images` (concept `/images/concepts/...`) | 23 | +7 | 30 |
| `product_images` for `fine-merino-scarf` | 0 | 0 | 0 |

---

## 3. Inserted `product_images` Rows

| # | Slug | SKU | `product_images.id` | `image_path` | `color_name` | Disk Bytes |
|---:|---|---|---|---|---|---:|
| 1 | `architectural-leather-tote` | `AUR-AC-002-BLA-OS` | `ed32a045-3554-4ddc-9e7d-066bdd705ff4` | `/images/concepts/architectural-leather-tote/front.jpg` | `Black` | 556,927 |
| 2 | `minimal-cardholder` | `AUR-AC-005-BLA-OS` | `898b77dd-ceaa-4a63-9628-8b06489bb0e7` | `/images/concepts/minimal-cardholder/front.jpg` | `Black` | 615,333 |
| 3 | `structured-wool-cap` | `AUR-AC-004-BLA-OS` | `86b6f729-6c40-4fe1-950b-f05733d3b460` | `/images/concepts/structured-wool-cap/front.jpg` | `Black` | 482,939 |
| 4 | `ecru-bull-denim-jean` | `AUR-DN-003-STO-28` | `7eece301-b1b3-4c88-95cc-613777d83ade` | `/images/concepts/ecru-bull-denim-jean/front.jpg` | `Stone` | 476,335 |
| 5 | `pleated-wide-denim-trouser` | `AUR-DN-004-BLA-28` | `d0d99274-3540-428a-8498-014a67643da9` | `/images/concepts/pleated-wide-denim-trouser/front.jpg` | `Black` | 465,863 |
| 6 | `raw-rinse-cropped-jean` | `AUR-DN-005-BLA-28` | `98c6d303-ea07-4c19-8b82-bfa43d8a7b94` | `/images/concepts/raw-rinse-cropped-jean/front.jpg` | `Black` | 474,947 |
| 7 | `cashmere-blend-polo-knit` | `AUR-KN-005-BLA-L` | `c1d59a48-1472-4571-9d8c-ae134f08c0ab` | `/images/concepts/cashmere-blend-polo-knit/front.jpg` | `Black` | 506,247 |

---

## 4. Verification Results

- **SQLite Integrity (`auren_commerce.db`):** `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = 0` issues, `0` duplicate `(product_id, image_path)` pairs, `0` products with multiple `is_primary = 1` rows, `0` rows for `fine-merino-scarf`.
- **FastAPI Product Resolution (`GET /api/v1/products/{slug}`):**
  - All `7 / 7` published products returned HTTP `200` with `primary_image.image_path` matching the exact `/images/concepts/<slug>/front.jpg` file on disk.
  - `fine-merino-scarf` returned HTTP `200` with `primary_image = null`.
- **Frontend Resolution & Typecheck:**
  - Inspected `frontend/components/product/ProductCard.tsx`, `frontend/components/product/ProductDetailView.tsx`, and `frontend/lib/media-assets.ts`; all resolve `primary_image.image_path` and `product.images` directly from the backend payload.
  - `cd frontend && npx tsc --noEmit` passed with exit code `0`.
- **Backend Pytest Regression:**
  - `cd backend && .venv/bin/python -m pytest tests/test_catalogue_100.py tests/test_catalogue_60.py tests/test_commerce_api.py tests/test_merchandising_m17_1.py -q` → **13 passed in 3.75s** (`0` failures).
