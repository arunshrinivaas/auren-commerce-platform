# AUREN — Product Imagery BATCH-04 Publication Plan

**Status:** `PUBLISHED_AND_VERIFIED`  
**Date:** 2026-12-20  
**Target Batch:** `BATCH-04` (8 primary product images)

---

## 1. Mandatory BATCH-03 Verification Audit

- **Initial Command Failure (`verify SQLite and FastAPI product responses`):** Exited with code `1` due to `sqlite3.OperationalError: no such column: p.sku` (`sku` resides on `product_variants`, not `products`).
- **Rerun Verification:** The rerun removed `p.sku` from the `products` SELECT, preserved all integrity, count, duplicate-path, multi-primary, and FastAPI `httpx.AsyncClient` checks, and added verification of all 16 `BATCH-01` and `BATCH-02` primary images.
- **Outcome:** All checks passed (`PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check(product_images) = 0`, `product_images = 97`, all 8 `BATCH-03` API endpoints `200`, `footwear_total = 10`, `accessories_total = 30`). No unresolved discrepancy remains.

---

## 2. Live Database Baseline & Exclusions

- **Live Counts:** `100` products (`100` active), `536` variants, `97` `product_images` (`57` products with primary images, `43` without primary images).
- **Integrity:** `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check(product_images) = 0`, `0` duplicate `image_path` rows, `0` multi-primary products, `0` missing disk files.
- **Previous Batch Exclusions:** All 24 products published in `BATCH-01` (8), `BATCH-02` (8), and `BATCH-03` (8) are excluded.

---

## 3. Selected BATCH-04 Candidates (Unambiguous Manifest Allocation)

Source: `docs/product-imagery-generation-manifest.json` (`batch_id == "BATCH-04"`).

| # | Slug | Name | Primary SKU | Category | Primary Colour | Material & Design Spec | Target Path |
|---|---|---|---|---|---|---|---|
| 1 | `everyday-leather-backpack` | Everyday Leather Backpack | `AUR-ACC-BAG-003-BLA-OS` | Bags & Carry | Black | Grained calfskin, padded mesh back panel; clean-lined commuter backpack with concealed side laptop access and tonal hardware | `frontend/public/images/concepts/everyday-leather-backpack/front.jpg` |
| 2 | `minimal-crossbody-bag` | Minimal Crossbody Bag | `AUR-ACC-BAG-002-BLA-OS` | Bags & Carry | Black | Smooth calfskin, YKK Excella zip; slim rectangular crossbody pouch with concealed zip closure and adjustable webbing strap | `frontend/public/images/concepts/minimal-crossbody-bag/front.jpg` |
| 3 | `structured-leather-tote` | Structured Leather Tote | `AUR-ACC-BAG-001-BLA-OS` | Bags & Carry | Black | Full-grain pebble calfskin, cotton twill lining; vertical architectural tote with bridle handles | `frontend/public/images/concepts/structured-leather-tote/front.jpg` |
| 4 | `travel-organiser-pouch` | Travel Organiser Pouch | `AUR-ACC-BAG-006-BLA-OS` | Bags & Carry | Black | Coated cotton canvas with structured leather base & pull; zip-around dopp & tech organiser pouch | `frontend/public/images/concepts/travel-organiser-pouch/front.jpg` |
| 5 | `weekender-duffel` | Weekender Duffel | `AUR-ACC-BAG-004-BLA-OS` | Bags & Carry | Black | 18oz cotton canvas body with full-grain leather trim; cabin-sized overnight duffel with detachable shoulder strap | `frontend/public/images/concepts/weekender-duffel/front.jpg` |
| 6 | `cashmere-blend-scarf` | Cashmere-Blend Scarf | `AUR-ACC-EVD-003-MUT-OS` | Everyday Accessories | Muted Grey | Double-faced brushed cashmere-merino wool blend; clean selvedge/minimal finish, restrained neutral tone | `frontend/public/images/concepts/cashmere-blend-scarf/front.jpg` |
| 7 | `leather-gloves` | Leather Gloves | `AUR-ACC-EVD-004-BLA-L` | Everyday Accessories | Black | Supple lambskin leather dress gloves lined in fine-gauge merino knit with clean tonal wrist vent | `frontend/public/images/concepts/leather-gloves/front.jpg` |
| 8 | `merino-wool-scarf` | Merino Wool Scarf | `AUR-ACC-EVD-002-CHA-OS` | Everyday Accessories | Charcoal | 100% extra-fine merino wool, fine-woven with clean eyelash fringe and generous drape | `frontend/public/images/concepts/merino-wool-scarf/front.jpg` |

---

## 4. Image Generation, QA & Publication Plan

1. **Generation:** Generate 8 independent 3:4 portrait editorial photographs (`864×1152` JPEG) on warm travertine/stone plinth against warm neutral `#F2EFE9` studio backdrop, soft directional lighting, zero text/watermarks/logos.
2. **Independent QA:** Inspect all 8 individual JPEGs at full resolution plus a 4×2 contact sheet (`docs/product-imagery-batch-04-contact-sheet.jpg`). Every image must achieve `APPROVED_FOR_CATALOGUE`.
3. **Backup & Atomic Publication:** Take a timestamped SQLite backup under `backend/backups/` and insert all 8 `ProductImage` rows in one atomic `AsyncSessionLocal` transaction.
4. **Rollback Plan:** Any failure rolls back the SQLAlchemy transaction immediately; the timestamped backup provides full point-in-time restoration if needed.
