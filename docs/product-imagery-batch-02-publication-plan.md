# AUREN — BATCH-02 Controlled Catalogue Image Publication Plan

**Date:** 2026-12-19  
**Source QA Reports:**
- [`docs/product-imagery-batch-02-report.md`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-02-report.md)
- [`docs/product-imagery-batch-02-group-01-qa-report.md`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-02-group-01-qa-report.md)
- [`docs/product-imagery-batch-02-group-02-qa-report.md`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-02-group-02-qa-report.md)  
**Target Database:** `backend/auren_commerce.db` (via SQLAlchemy async `ProductImage` ORM model)

---

## 1. Exact Eight Product-to-Image Mappings

| # | Product ID | Slug | SKU | `image_path` | `color_name` | `display_order` | `is_primary` | `alt_text` |
|---:|---|---|---|---|---|---:|---|---|
| 1 | `e59bb0c9-9037-47df-9de7-c5670cf3a1bf` | `fine-merino-cardigan` | `AUR-KN-002-CHA-L` | `/images/concepts/fine-merino-cardigan/front.jpg` | `Charcoal` | `0` | `true` | `AUREN Fine Merino Cardigan in Charcoal — Front view` |
| 2 | `1d78748d-ab16-4d24-a2a9-90fef4949996` | `merino-sleeveless-vest` | `AUR-KN-004-CHA-L` | `/images/concepts/merino-sleeveless-vest/front.jpg` | `Charcoal` | `0` | `true` | `AUREN Merino Sleeveless Vest in Charcoal — Front view` |
| 3 | `3521ef17-44e5-43c8-a193-ea172f2f5ceb` | `ribbed-fisherman-rollneck` | `AUR-KN-003-CHA-L` | `/images/concepts/ribbed-fisherman-rollneck/front.jpg` | `Charcoal` | `0` | `true` | `AUREN Ribbed Fisherman Rollneck in Charcoal — Front view` |
| 4 | `f4230fa3-0f8e-47a4-8995-edf6f5d19b3b` | `technical-waxed-field-jacket` | `AUR-OW-004-BLA-L` | `/images/concepts/technical-waxed-field-jacket/front.jpg` | `Black` | `0` | `true` | `AUREN Technical Waxed Field Jacket in Black — Front view` |
| 5 | `d56b914e-a296-4b11-b408-f95cc8b215c4` | `unstructured-wool-blazer` | `AUR-OW-005-CHA-L` | `/images/concepts/unstructured-wool-blazer/front.jpg` | `Charcoal` | `0` | `true` | `AUREN Unstructured Wool Blazer in Charcoal — Front view` |
| 6 | `7cc1bb3b-332d-4b18-8a47-6ad313a256e1` | `leather-chelsea-boot` | `AUR-FW-BOT-001-BLA-UK10` | `/images/concepts/leather-chelsea-boot/front.jpg` | `Black` | `0` | `true` | `AUREN Leather Chelsea Boot in Black — Front view` |
| 7 | `e7a4ce4e-a24e-49ef-84d7-65b7a0553b1d` | `minimal-leather-sandal` | `AUR-FW-SND-001-BLA-UK10` | `/images/concepts/minimal-leather-sandal/front.jpg` | `Black` | `0` | `true` | `AUREN Minimal Leather Sandal in Black — Front view` |
| 8 | `5ed5b260-4282-4918-b68a-de44a571c4ca` | `suede-chukka-boot` | `AUR-FW-BOT-002-CHA-UK10` | `/images/concepts/suede-chukka-boot/front.jpg` | `Charcoal` | `0` | `true` | `AUREN Suede Chukka Boot in Charcoal — Front view` |

---

## 2. Existing Records, Conflicts & Transaction Strategy

- **Existing `product_images` rows for all 8 target products:** `0` (`0` conflicts).
- **Backup:** Create an online SQLite backup (`backend/backups/auren_commerce_pre_batch02_pub_<TIMESTAMP>.db`) and verify `PRAGMA integrity_check = ok` before opening the write transaction.
- **Single Atomic Transaction (`AsyncSessionLocal` + `async with session.begin():`):**
  - Verify each `Product` exists by `(id, slug)` and `frontend/public<image_path>` exists on disk.
  - Idempotency check: if `(product_id, image_path)` already exists, skip; if any other `ProductImage` row exists on `product_id`, raise to roll back all 8 inserts.
  - Insert 8 `ProductImage` rows (`display_order=0`, `is_primary=True`).
- **Preserved State:** `BATCH-01` (`8` rows), existing RTW (`50` rows), prior concepts (`23` rows), and all `products` / `product_variants` fields remain untouched.

---

## 3. Expected Before / After Record Counts

| Metric | Before | Delta | After |
|---|---:|---:|---:|
| `products` | 100 | 0 | 100 |
| `product_variants` | 536 | 0 | 536 |
| `product_images` (total) | 81 | +8 | 89 |
| `product_images` (non-concept / approved RTW) | 50 | 0 | 50 |
| `product_images` (concept `/images/concepts/...`) | 31 | +8 | 39 |
