# AUREN — BATCH-01 Controlled Catalogue Image Publication Plan

**Date:** 2026-12-19  
**Source QA Report:** [`docs/product-imagery-batch-01-qa-report.md`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-01-qa-report.md)  
**Source QA Results:** [`docs/product-imagery-batch-01-qa-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-01-qa-results.json)  
**Target Database:** `backend/auren_commerce.db` (via SQLAlchemy async `ProductImage` ORM model)

---

## 1. Scope & Exclusions

- **Publish (7 QA-approved products):**
  1. `architectural-leather-tote` (`AUR-AC-002-BLA-OS`)
  2. `minimal-cardholder` (`AUR-AC-005-BLA-OS`)
  3. `structured-wool-cap` (`AUR-AC-004-BLA-OS`)
  4. `ecru-bull-denim-jean` (`AUR-DN-003-STO-28`)
  5. `pleated-wide-denim-trouser` (`AUR-DN-004-BLA-28`)
  6. `raw-rinse-cropped-jean` (`AUR-DN-005-BLA-28`)
  7. `cashmere-blend-polo-knit` (`AUR-KN-005-BLA-L`)
- **Explicitly Excluded:**
  - `fine-merino-scarf` (`AUR-AC-003-CHA-OS`, `fba32841-4613-4a08-a1ec-fdc1ff57507c`) — remains `GENERATED_PENDING_REVIEW` and receives **no** `product_images` row.
- **Unchanged Fields:** `products` (`approval_status`, `is_active`, `price_paise`), `product_variants` (`stock_quantity`, `is_active`, `price_override_paise`), reviews, and all existing `73` `product_images` rows remain untouched.

---

## 2. Exact Seven Product-to-Image Mappings

| # | Product ID | Slug | SKU | `image_path` | `color_name` | `display_order` | `is_primary` | `alt_text` |
|---:|---|---|---|---|---|---:|---|---|
| 1 | `7d73cd58-067c-4050-a60a-24b26f269665` | `architectural-leather-tote` | `AUR-AC-002-BLA-OS` | `/images/concepts/architectural-leather-tote/front.jpg` | `Black` | `0` | `true` | `AUREN Architectural Leather Tote in Black — Front view` |
| 2 | `d6b3888d-d6e0-41ef-aacf-0c660f5ce7c0` | `minimal-cardholder` | `AUR-AC-005-BLA-OS` | `/images/concepts/minimal-cardholder/front.jpg` | `Black` | `0` | `true` | `AUREN Minimal Cardholder in Black — Front view` |
| 3 | `69ef2b96-92a7-463b-a001-260004100843` | `structured-wool-cap` | `AUR-AC-004-BLA-OS` | `/images/concepts/structured-wool-cap/front.jpg` | `Black` | `0` | `true` | `AUREN Structured Wool Cap in Black — Front view` |
| 4 | `1fd68d32-2129-4efd-9040-ba266843357f` | `ecru-bull-denim-jean` | `AUR-DN-003-STO-28` | `/images/concepts/ecru-bull-denim-jean/front.jpg` | `Stone` | `0` | `true` | `AUREN Ecru Bull Denim Jean in Stone — Front view` |
| 5 | `bac10b81-b2eb-4988-8ff6-242a2da97b9e` | `pleated-wide-denim-trouser` | `AUR-DN-004-BLA-28` | `/images/concepts/pleated-wide-denim-trouser/front.jpg` | `Black` | `0` | `true` | `AUREN Pleated Wide Denim Trouser in Black — Front view` |
| 6 | `813d3503-f339-4633-bebe-c290e6a775cc` | `raw-rinse-cropped-jean` | `AUR-DN-005-BLA-28` | `/images/concepts/raw-rinse-cropped-jean/front.jpg` | `Black` | `0` | `true` | `AUREN Raw Rinse Cropped Jean in Black — Front view` |
| 7 | `9fafa400-da31-4451-8105-8c447916642a` | `cashmere-blend-polo-knit` | `AUR-KN-005-BLA-L` | `/images/concepts/cashmere-blend-polo-knit/front.jpg` | `Black` | `0` | `true` | `AUREN Cashmere-Blend Polo Knit in Black — Front view` |

---

## 3. Existing Records, Conflicts & Ambiguity Check

- **Existing `product_images` rows for the 7 target products:** `0` across all 7 products (`IMGS=[]`).
- **Existing `product_images` rows for `fine-merino-scarf`:** `0`.
- **Variant `color_name` alignment:** All 7 target `color_name` values (`Black`, `Stone`) exist as active `product_variants.color_name` values for their respective products.
- **Conflicts:** None. Zero existing rows will be overwritten or deleted.

---

## 4. Database Contract, Constraints & Transaction Strategy

- **ORM Model:** `app.commerce.models.catalog.ProductImage` (`__tablename__ = "product_images"`).
  - `id`: UUID `String(36)` primary key
  - `product_id`: `String(36)` FK `products.id` (`ondelete="CASCADE"`), `nullable=False`
  - `image_path`: `String(500)`, `nullable=True`
  - `alt_text`: `String(255)`, `nullable=False`
  - `color_name`: `String(60)`, `nullable=True`
  - `display_order`: `Integer`, `nullable=False`, `default=0`
  - `is_primary`: `Boolean`, `nullable=False`, `default=False`
  - `created_at`: `DateTime(timezone=True)`, `nullable=False`
- **Backup:** Before opening the write transaction, copy `backend/auren_commerce.db` (using SQLite online backup API so WAL state is cleanly consolidated) to `backend/backups/auren_commerce_pre_batch01_pub_<TIMESTAMP>.db`.
- **Single Atomic Transaction + Idempotency:**
  - Use `async with AsyncSessionLocal() as session:` and `async with session.begin():`.
  - For each of the 7 products:
    1. Verify the `Product` exists with matching `id` and `slug`, and verify the local file `frontend/public<image_path>` exists on disk.
    2. Check for existing `ProductImage` rows on `product_id`:
       - If an identical `(product_id, image_path)` row already exists, skip (idempotent no-op).
       - If any other `ProductImage` row already exists on `product_id`, abort and roll back the entire transaction so no duplicate/conflicting mappings are created.
    3. Insert one `ProductImage` row (`display_order=0`, `is_primary=True`).
  - If any validation or DB operation raises an error, the `session.begin()` context rolls back the entire transaction cleanly.

---

## 5. Expected Before / After Record Counts

| Metric | Before | Delta | After |
|---|---:|---:|---:|
| `products` | 100 | 0 | 100 |
| `product_variants` | 536 | 0 | 536 |
| `product_images` (total) | 73 | +7 | 80 |
| `product_images` (non-concept / approved RTW) | 50 | 0 | 50 |
| `product_images` (concept `/images/concepts/...`) | 23 | +7 | 30 |
| `product_images` for `fine-merino-scarf` | 0 | 0 | 0 |
