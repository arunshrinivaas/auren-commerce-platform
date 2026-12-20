# AUREN — BATCH-03 Controlled Catalogue Image Publication Plan

**Date:** 2026-12-19  
**Contact Sheet:** [`docs/product-imagery-batch-03-contact-sheet.jpg`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/product-imagery-batch-03-contact-sheet.jpg) (`1868×1336`, `430,207` bytes)  
**Target Database:** `backend/auren_commerce.db` (via SQLAlchemy async `ProductImage` ORM model)

---

## 1. Exact Eight Product-to-Image Mappings (All `APPROVED_FOR_CATALOGUE`)

| # | Product ID | Slug | SKU | `image_path` | `color_name` | `display_order` | `is_primary` | SHA256 |
|---:|---|---|---|---|---|---:|---|---|
| 1 | `24f355e3-0021-4de5-b5f0-5689c6829aad` | `minimal-derby-shoe` | `AUR-FW-DRB-001-BLA-UK10` | `/images/concepts/minimal-derby-shoe/front.jpg` | `Black` | `0` | `true` | `641f6d5dc640884ff3cd88fc9986b6436469e07ee8320ff7f0cdb78629580055` |
| 2 | `b26338c7-b85e-4191-909a-95a27c25a106` | `penny-loafer` | `AUR-FW-LOF-001-BLA-UK10` | `/images/concepts/penny-loafer/front.jpg` | `Black` | `0` | `true` | `ef6e5af0a123ca0f8a884cd078079158158a4e77cf6920657166a9f839b67e3b` |
| 3 | `00f9de07-10e6-4763-b6e1-673de8321e8a` | `suede-driving-loafer` | `AUR-FW-LOF-002-ESP-UK10` | `/images/concepts/suede-driving-loafer/front.jpg` | `Espresso` | `0` | `true` | `cefbde3748d247782f81cd7c7235785d0c5b667c0608235b995dc9d9da663e4c` |
| 4 | `c3681465-aa30-4914-95bd-b6033841a568` | `leather-low-top-sneaker` | `AUR-FW-SNK-004-BLA-UK10` | `/images/concepts/leather-low-top-sneaker/front.jpg` | `Black` | `0` | `true` | `c677c90cc34d8d598d8a9a4e7b720a05868dc477a40cb32ab21dac9c0cd5b152` |
| 5 | `7d39f8b4-811c-433b-81d0-3c99e103d1af` | `minimal-leather-sneaker` | `AUR-FW-SNK-001-BLA-UK10` | `/images/concepts/minimal-leather-sneaker/front.jpg` | `Black` | `0` | `true` | `460036cb760b6d018a18a9c47a4e145fa063f71b2d6085a60feb99ecd64de6ef` |
| 6 | `f8a1aac8-016f-4b65-8f3a-ba6f07ef65d5` | `retro-runner-sneaker` | `AUR-FW-SNK-003-BLA-UK10` | `/images/concepts/retro-runner-sneaker/front.jpg` | `Black` | `0` | `true` | `f99085ee3b03a988e32d28be15f7631c5e9339fa920cdbdd3fc119d87e6af05d` |
| 7 | `114893d2-51cd-4bb5-a9e8-d718bb22b428` | `suede-court-sneaker` | `AUR-FW-SNK-002-CHA-UK10` | `/images/concepts/suede-court-sneaker/front.jpg` | `Charcoal` | `0` | `true` | `48127b7709e5dc01a22bb702480b8b0166f1cfaffaad6dbcde9743885c549f1b` |
| 8 | `82a31749-b0c5-4f3b-ba9e-c187a30248bb` | `compact-sling-bag` | `AUR-ACC-BAG-005-BLA-OS` | `/images/concepts/compact-sling-bag/front.jpg` | `Black` | `0` | `true` | `9d90e7d23a5c2384e2958c2506116088d0919276f7d64d1e0394a764d2c58b7c` |

---

## 2. Transaction & Backup Strategy

- Create SQLite online backup before publication (`backend/backups/auren_commerce_pre_batch03_pub_<TIMESTAMP>.db`) and verify `PRAGMA integrity_check = ok`.
- Publish all 8 `ProductImage` rows in one idempotent `async with session.begin():` transaction; roll back all 8 if any verification or insert fails.
- Expected `product_images` count: `89 → 97` (`50` non-concept RTW + `47` concept).
