# AUREN — Commercial Availability Alignment Report

**Status:** `BLOCKED_BY_INVENTORY_AND_APPROVAL`  
**Date:** 2026-12-20  
**Database Modified:** `false` (no products falsely marked Ready to Ship)  
**Machine-Readable Results:** `docs/commercial-availability-alignment-results.json`

---

## 1. Live Database Baseline vs. Prompt Assumption

- **Live Database Counts:** `100` products (`100` active), `536` variants, `105` `product_images`.
- **Image-Readiness Split:** `65` `READY` products (`57` pre-BATCH-04 + `8` BATCH-04) and `35` `COMING_SOON` products. (The prompt referenced the pre-BATCH-04 `57 / 43` split.)
- **Before & After Counts (Unchanged):**
  - `READY` & `AVAILABLE` (`is_purchasable = true`): `10`
  - `READY` & `UNAVAILABLE` (`is_purchasable = false`): `55`
  - `COMING_SOON` & `UNAVAILABLE` (`is_purchasable = false`): `35`
  - `changed_product_slugs`: `[]`

---

## 2. Purchase-Flow Blockers Preventing Alignment

Per Section 3 (*"If inventory or fulfilment constraints prevent any of the 57 products from being genuinely purchasable, report the exact products and blockers instead of falsely marking them Ready to Ship"*) and Section 4 (*"Do not change: Variants or SKUs"*), all **55** currently unavailable `READY` products are genuinely blocked from purchase by two independent, enforced rules:

1. **Zero Variant Inventory (`total_stock = 0`):** Every active variant across all 55 blocked `READY` products has `stock_quantity = 0` (`in_stock_variants = 0`). Both `backend/app/commerce/services/cart_service.py` (lines `282`, `408`, `492`) and `backend/app/commerce/services/order_service.py` (line `266`) enforce `stock_quantity >= quantity`.
2. **Product Approval (`approval_status = "COMING_SOON"`):** All 55 blocked `READY` products have `approval_status = "COMING_SOON"`, whereas `cart_service.py` (lines `262`, `318`) and `order_service.py` (lines `255`, `336`) require `Product.approval_status == "APPROVED"`.

---

## 3. Product Classification Breakdown

- **Already Purchasable (`10` `READY` products, `APPROVED`, `in_stock > 0`):**
  `boxy-poplin-overshirt`, `cropped-drawstring-trouser`, `cropped-wool-blouson`, `double-pleated-wool-trouser`, `fine-merino-crewneck`, `heavyweight-jersey-tee`, `minimal-leather-belt`, `selvedge-straight-denim`, `stand-collar-twill-shirt`, `unlined-architectural-mac`.
- **Blocked `READY` Products (`55` products — `approval_status = "COMING_SOON"`, `total_stock = 0`):**
  Full list recorded in `docs/commercial-availability-alignment-results.json` (`blocked_ready_slugs`).
- **Remaining `COMING_SOON` Products (`35` products — no primary image, `approval_status = "COMING_SOON"`, `total_stock = 0`):**
  Full list recorded in `docs/commercial-availability-alignment-results.json` (`coming_soon_slugs`).

---

## 4. Verification Results

- **Backend Pytest Suite:** `.venv/bin/python -m pytest tests/test_catalogue_100.py tests/test_catalogue_60.py tests/test_commerce_api.py tests/test_merchandising_m17_1.py -q` → **13 passed**.
- **Frontend Checks:** `npx tsc --noEmit` → passed; `npm run lint` → passed (`0` errors, `13` pre-existing warnings).

---

## 5. Required Action to Unblock Commercial Activation

To make the 55 `READY` products genuinely purchasable without bypassing inventory or approval controls, an authorized commercial activation workflow must supply verified variant stock (`stock_quantity > 0`) and transition `approval_status` from `COMING_SOON` to `APPROVED` for confirmed SKUs.
