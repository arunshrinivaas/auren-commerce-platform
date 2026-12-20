# AUREN — BATCH-01 Final Closure Report

**Date:** 2026-12-19  
**Batch Status:** **`CLOSED — 8 / 8 APPROVED & PUBLISHED`**  
**Machine-Readable Results:** [`docs/product-imagery-batch-01-final-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-01-final-results.json)  
**Pre-Scarf DB Backup:** [`backend/backups/auren_commerce_pre_scarf_pub_20261219_130555.db`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/backups/auren_commerce_pre_scarf_pub_20261219_130555.db) (`PRAGMA integrity_check = ok`)  
**Held Scarf Original Backup:** [`backend/backups/fine-merino-scarf_front_held_original_20261219_130555.jpg`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/backups/fine-merino-scarf_front_held_original_20261219_130555.jpg) (`sha256: 9c3790af62514cb3aff462feda12857aea01603735b940360418035ae8a6f980`)

---

## 1. Final Publication Summary

- **Scarf Correction Published:** The independently QA-approved `fine-merino-scarf` candidate (`sha256: bbe0973554b79b8e7e8829ced1a2050738c002f02310e8b21225abffa070065e`) was promoted to `frontend/public/images/concepts/fine-merino-scarf/front.jpg` after backing up the held original, and mapped in `product_images` (`id: 464ab6a3-16eb-4cca-af73-1b47f8a8da98`, `color_name: Charcoal`, `is_primary: true`) in a single idempotent SQLAlchemy transaction.
- **Total BATCH-01 Coverage:** **`8 / 8`** products approved and published.
- **Preserved State:** All 7 previously published `BATCH-01` mappings, all 50 existing RTW mappings, and all 23 prior concept mappings remain unchanged. Stock, pricing, availability, and variants were not modified. `BATCH-02` was not started.

---

## 2. Final Database Counts

| Metric | Count |
|---|---:|
| `products` | 100 |
| `product_variants` | 536 |
| `product_images` (total) | 81 |
| `product_images` (non-concept / approved RTW) | 50 |
| `product_images` (concept `/images/concepts/...`) | 31 |
| `BATCH-01` published primary images | 8 |

---

## 3. Complete BATCH-01 Published Mappings & SHA256 Hashes

| # | Slug | SKU | `product_images.id` | `image_path` | `color_name` | Bytes | SHA256 |
|---:|---|---|---|---|---|---:|---|
| 1 | `architectural-leather-tote` | `AUR-AC-002-BLA-OS` | `ed32a045-3554-4ddc-9e7d-066bdd705ff4` | `/images/concepts/architectural-leather-tote/front.jpg` | `Black` | 556,927 | `d220d00bde361156336f27afb6dca43676363be08a0a60af045c80ff42cb786e` |
| 2 | `fine-merino-scarf` | `AUR-AC-003-CHA-OS` | `464ab6a3-16eb-4cca-af73-1b47f8a8da98` | `/images/concepts/fine-merino-scarf/front.jpg` | `Charcoal` | 310,137 | `bbe0973554b79b8e7e8829ced1a2050738c002f02310e8b21225abffa070065e` |
| 3 | `minimal-cardholder` | `AUR-AC-005-BLA-OS` | `898b77dd-ceaa-4a63-9628-8b06489bb0e7` | `/images/concepts/minimal-cardholder/front.jpg` | `Black` | 615,333 | `ad155ad4ba11b138b5c1a1d0b0d1a5d58b4a2198f5264594b11072d7bd026b94` |
| 4 | `structured-wool-cap` | `AUR-AC-004-BLA-OS` | `86b6f729-6c40-4fe1-950b-f05733d3b460` | `/images/concepts/structured-wool-cap/front.jpg` | `Black` | 482,939 | `26a09d392b929ee66afc410477b9e9dcd806409da79ae195de5e47d8d7cc8ece` |
| 5 | `ecru-bull-denim-jean` | `AUR-DN-003-STO-28` | `7eece301-b1b3-4c88-95cc-613777d83ade` | `/images/concepts/ecru-bull-denim-jean/front.jpg` | `Stone` | 476,335 | `3d3ec358ea1352f5d6f3bb376ccecd5c6d8c83f37706113ce7afb103935d7e26` |
| 6 | `pleated-wide-denim-trouser` | `AUR-DN-004-BLA-28` | `d0d99274-3540-428a-8498-014a67643da9` | `/images/concepts/pleated-wide-denim-trouser/front.jpg` | `Black` | 465,863 | `4e08f49486a5c174b30e977bb701e1369b30cd31947c1d6363b946eda85ff5d2` |
| 7 | `raw-rinse-cropped-jean` | `AUR-DN-005-BLA-28` | `98c6d303-ea07-4c19-8b82-bfa43d8a7b94` | `/images/concepts/raw-rinse-cropped-jean/front.jpg` | `Black` | 474,947 | `bd1b7eacae66e8592524c86a4325e52c239b855e73ba0830488b5c28f0065741` |
| 8 | `cashmere-blend-polo-knit` | `AUR-KN-005-BLA-L` | `c1d59a48-1472-4571-9d8c-ae134f08c0ab` | `/images/concepts/cashmere-blend-polo-knit/front.jpg` | `Black` | 506,247 | `c380b0d822619d88103567caec5d7ab64c25799ee1ad46bf97464e7656e2a262` |

---

## 4. Verification & Test Results

- **FastAPI Product Resolution (`GET /api/v1/products/{slug}`):** All `8 / 8` products returned HTTP `200` with `primary_image.image_path` matching `/images/concepts/<slug>/front.jpg`.
- **Image Asset Verification:** All `8 / 8` files exist and decode as valid `864×1152` `JPEG` images with matching SHA256 hashes.
- **SQLite Integrity:** `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = 0` issues, `0` duplicate `(product_id, image_path)` pairs, `0` products with multiple `is_primary = 1` rows.
- **Backend Pytest:** `cd backend && .venv/bin/python -m pytest tests/test_catalogue_100.py tests/test_catalogue_60.py tests/test_commerce_api.py tests/test_merchandising_m17_1.py -q` → **13 passed in 5.76s**.
- **Frontend Typecheck:** `cd frontend && npx tsc --noEmit` → exit code `0`.

---

## 5. Remaining Limitations

1. `BATCH-01` covers primary front images only; secondary views and secondary colourway photography remain for subsequent batches.
2. `ecru-bull-denim-jean` uses mid-torso-to-shoe framing whereas `pleated-wide-denim-trouser` and `raw-rinse-cropped-jean` use full-body framing.
3. `BATCH-02` has not been started.
