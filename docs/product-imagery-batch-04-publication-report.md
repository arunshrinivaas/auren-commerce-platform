# AUREN — Product Imagery BATCH-04 Publication Report

**Status:** `PUBLISHED_AND_VERIFIED`  
**Date:** 2026-12-20  
**Backup:** `/Users/arun/Documents/Projects/AUREN - ECommerce/backend/backups/auren_commerce_pre_batch04_pub_20261220_095253.db`  
**Contact Sheet:** `docs/product-imagery-batch-04-contact-sheet.jpg`  
**Publication Plan:** `docs/product-imagery-batch-04-publication-plan.md`  
**Machine-Readable Results:** `docs/product-imagery-batch-04-publication-results.json`

---

## 1. Summary

All 8 `BATCH-04` primary product images (`AUREN Accessories` — 5 Bags & Carry, 3 Everyday Accessories) were generated after the quota probe succeeded, normalized to `864×1152` JPEG (3:4 portrait), independently visually QA-approved (`APPROVED_FOR_CATALOGUE`), and atomically published to `backend/auren_commerce.db` via SQLAlchemy.

- **Products:** `100` (`100` active)
- **Product Variants:** `536`
- **Product Images:** `97` → `105`
- **Cumulative Newly Published Images (`BATCH-01`–`BATCH-04`):** `32` (`24` previous + `8` BATCH-04)
- **BATCH-01 / BATCH-02 / BATCH-03 Integrity:** All 24 previously published primary images remain intact and unmodified.
- **BATCH-03 Initial Failure Audit:** Previously documented in `docs/product-imagery-batch-04-publication-plan.md` (`sqlite3.OperationalError: no such column: p.sku`, resolved on rerun with all checks passing).

---

## 2. Published BATCH-04 Records

| Slug | SKU | Color | Image Path | Bytes | SHA256 | QA Decision |
|---|---|---|---|---:|---|---|
| `everyday-leather-backpack` | `AUR-ACC-BAG-003-BLA-OS` | Black | `/images/concepts/everyday-leather-backpack/front.jpg` | 216,303 | `720a494a59f5347aeec4a7267dc5f3e4f24ab3886b601b0fda1f4331a2e2c2d0` | `APPROVED_FOR_CATALOGUE` |
| `minimal-crossbody-bag` | `AUR-ACC-BAG-002-BLA-OS` | Black | `/images/concepts/minimal-crossbody-bag/front.jpg` | 225,219 | `316b92e169e3692a55a9451ac12852f8f79042cf312c7c070b4555c1136cd345` | `APPROVED_FOR_CATALOGUE` |
| `structured-leather-tote` | `AUR-ACC-BAG-001-BLA-OS` | Black | `/images/concepts/structured-leather-tote/front.jpg` | 207,422 | `74f7af2bf3b4772d22c60ad8726754d1949edb7c2f749e7f8094e6097fdad9d5` | `APPROVED_FOR_CATALOGUE` |
| `travel-organiser-pouch` | `AUR-ACC-BAG-006-BLA-OS` | Black | `/images/concepts/travel-organiser-pouch/front.jpg` | 192,069 | `cba0c75f8e40f5820f7beaf6fd4e12447047140cd9d0e39c68634dd6297bf648` | `APPROVED_FOR_CATALOGUE` |
| `weekender-duffel` | `AUR-ACC-BAG-004-BLA-OS` | Black | `/images/concepts/weekender-duffel/front.jpg` | 189,335 | `fe5c0866995d1ab0d01dd8eeb66ebedc49c64b0b0e39c3fcdcf41eb79a289747` | `APPROVED_FOR_CATALOGUE` |
| `cashmere-blend-scarf` | `AUR-ACC-EVD-003-MUT-OS` | Muted Grey | `/images/concepts/cashmere-blend-scarf/front.jpg` | 264,571 | `4942d44236bf9209bdcb7a51343e7f1426941c15cc142976039a3cc00c3dd959` | `APPROVED_FOR_CATALOGUE` |
| `leather-gloves` | `AUR-ACC-EVD-004-BLA-L` | Black | `/images/concepts/leather-gloves/front.jpg` | 230,834 | `d99e7abb3eeb4b0aabae633bb2e0ea0b371238d971107aa5d53f4a3616168ca7` | `APPROVED_FOR_CATALOGUE` |
| `merino-wool-scarf` | `AUR-ACC-EVD-002-CHA-OS` | Charcoal | `/images/concepts/merino-wool-scarf/front.jpg` | 278,413 | `ab3e22bb7f96e40abb5f5ef37c2c886898fa08564fd36452b6a542b06b44ec8b` | `APPROVED_FOR_CATALOGUE` |

---

## 3. Post-Publication Verification Results

- **SQLite Integrity:** `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check(product_images)` = `0` errors, `0` duplicate `image_path` rows, `0` multi-primary products, `24` previous primary images intact.
- **FastAPI Endpoints (`httpx.AsyncClient`):**
  - All 8 `BATCH-04` `/api/v1/products/{slug}` endpoints returned `200`, `image_readiness: "READY"`, and matching `primary_image.image_path`.
  - `/api/v1/products?department=accessories&page_size=50` returned `total: 30` (`9` `READY` + `21` `COMING_SOON`).
- **Backend Pytest Suite:** `.venv/bin/python -m pytest tests/test_catalogue_100.py tests/test_catalogue_60.py tests/test_commerce_api.py tests/test_merchandising_m17_1.py -q` → **13 passed**.
- **Frontend Checks:**
  - `npx tsc --noEmit` → passed.
  - `npm run lint` → passed (`0` errors, `13` pre-existing warnings).
  - `npm run build` → passed.
- **Live Storefront & Playwright Verification (`next start -p 3001 -H 127.0.0.1`):**
  - All 8 `BATCH-04` PDPs (`/products/<slug>`) returned HTTP `200` and loaded their `/images/concepts/<slug>/front.jpg` images (`complete: true`, `864×1152`).
  - `/shop?department=accessories` rendered `9` `READY` cards in `The Collection` and `15` `COMING_SOON` cards on page 1 with `0` broken images.
  - `PLAYWRIGHT_BASE_URL=http://127.0.0.1:3001 npx playwright test e2e/storefront-visibility-and-layout.spec.ts --reporter=line` → **4 passed**.
