# AUREN — BATCH-02 Controlled Catalogue Image Publication Report

**Date:** 2026-12-19  
**Batch Status:** **`CLOSED — 8 / 8 APPROVED & PUBLISHED`**  
**Publication Plan:** [`docs/product-imagery-batch-02-publication-plan.md`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-02-publication-plan.md)  
**Machine-Readable Results:** [`docs/product-imagery-batch-02-publication-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-02-publication-results.json)  
**Database Backup:** [`backend/backups/auren_commerce_pre_batch02_pub_20261219_175910.db`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/backups/auren_commerce_pre_batch02_pub_20261219_175910.db) (`PRAGMA integrity_check = ok`)

---

## 1. Publication Summary

- **Published:** `8 / 8` independently QA-approved `BATCH-02` primary images inserted in a single atomic SQLAlchemy async transaction (`AsyncSessionLocal`).
- **Preserved:** All `8` `BATCH-01` mappings, all `50` existing non-concept RTW rows, and all `23` prior concept rows remain intact. Product stock, pricing, availability, and variants were not modified. `BATCH-03` was not started.

---

## 2. Database Counts Before vs. After

| Metric | Before | Delta | After |
|---|---:|---:|---:|
| `products` | 100 | 0 | 100 |
| `product_variants` | 536 | 0 | 536 |
| `product_images` (total) | 81 | +8 | 89 |
| `product_images` (non-concept / approved RTW) | 50 | 0 | 50 |
| `product_images` (concept `/images/concepts/...`) | 31 | +8 | 39 |

---

## 3. Published `BATCH-02` `product_images` Rows

| # | Slug | SKU | `product_images.id` | `image_path` | `color_name` | SHA256 |
|---:|---|---|---|---|---|---|
| 1 | `fine-merino-cardigan` | `AUR-KN-002-CHA-L` | `dd9898b3-4dbb-4794-a964-b3c8cbac2319` | `/images/concepts/fine-merino-cardigan/front.jpg` | `Charcoal` | `580b2f5faf1151b41ec93dad0290edeb1ce086d879ae3cb51f40e6a553c84f49` |
| 2 | `merino-sleeveless-vest` | `AUR-KN-004-CHA-L` | `31f8ba7b-6b7f-49bd-90e0-48e8b0abcffe` | `/images/concepts/merino-sleeveless-vest/front.jpg` | `Charcoal` | `235b5eb76e533e83553fc24c697b30f61e945307d6f44fbb8919de74fc7debe1` |
| 3 | `ribbed-fisherman-rollneck` | `AUR-KN-003-CHA-L` | `ff6bb987-835a-47a6-8f8d-d8c67132d583` | `/images/concepts/ribbed-fisherman-rollneck/front.jpg` | `Charcoal` | `42a7865e6e7dc6f1629c51103427a8eeb29d443a7c9e842c8683be535276f50f` |
| 4 | `technical-waxed-field-jacket` | `AUR-OW-004-BLA-L` | `85811508-4e50-40c6-9973-6f7bf544101e` | `/images/concepts/technical-waxed-field-jacket/front.jpg` | `Black` | `2bbcfaed6ac6a67b6716e52f29ed4b7dddb10bc88edaf1acae9cdcbc1638ac18` |
| 5 | `unstructured-wool-blazer` | `AUR-OW-005-CHA-L` | `a4cde1e5-3212-4edc-adf6-11d300a8493a` | `/images/concepts/unstructured-wool-blazer/front.jpg` | `Charcoal` | `1c01bbd6b3be37e50a89f687c596b26f0da13cd54bbaddc4fcda5ca6641f99d0` |
| 6 | `leather-chelsea-boot` | `AUR-FW-BOT-001-BLA-UK10` | `105eeb7c-bd9d-43ff-8c03-a82880618846` | `/images/concepts/leather-chelsea-boot/front.jpg` | `Black` | `5030e3364036a3a498ecf1fe409b8cc6170bec163f75ccd0839a096ac83631ab` |
| 7 | `minimal-leather-sandal` | `AUR-FW-SND-001-BLA-UK10` | `296fd445-945c-4bdc-a067-540fd2f1d4e2` | `/images/concepts/minimal-leather-sandal/front.jpg` | `Black` | `9721ddc2bbbce92c9a2f2db95a897333fe5acd2ebf58b72c265fa5cb111502c5` |
| 8 | `suede-chukka-boot` | `AUR-FW-BOT-002-CHA-UK10` | `a2eb4721-8a8a-4e91-a576-c9a37cb20423` | `/images/concepts/suede-chukka-boot/front.jpg` | `Charcoal` | `1d8a9f3f578dbc1e7b11ba9deedb4a4e644fe7db70730ed71f1fcb4d7be9eca1` |

---

## 4. Verification & Test Results

- **SQLite Integrity:** `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = 0` issues, `0` duplicate `(product_id, image_path)` pairs, `0` multiple `is_primary = 1` rows.
- **FastAPI Product Resolution (`GET /api/v1/products/{slug}`):** All `8 / 8` `BATCH-02` products and all `8 / 8` `BATCH-01` products returned HTTP `200` with exact `primary_image.image_path` values matching `864×1152` `JPEG` files and SHA256 hashes on disk.
- **Department / Category Listings:** Footwear (`10`), Outerwear (`5`), Knitwear (`5`), and Ready to Ship (`10`) verified.
- **Backend Pytest:** `cd backend && .venv/bin/python -m pytest tests/test_catalogue_100.py tests/test_catalogue_60.py tests/test_commerce_api.py tests/test_merchandising_m17_1.py -q` → **13 passed in 5.53s**.
- **Frontend Typecheck, Lint & Production Build:** `npx tsc --noEmit` (`0` errors), `npm run lint` (`0` errors, `13` pre-existing warnings), `npm run build` (succeeded, `22/22` static pages).
