# AUREN — Inventory & Product Approval Onboarding Audit Report

**Status:** `AUDIT_COMPLETE`  
**Audit Date:** 2026-12-20  
**Database Modified:** `false` (strictly read-only audit)  
**Machine-Readable Results:** `docs/inventory-approval-onboarding-audit-results.json`

---

## 1. Executive Summary

- Of AUREN's **100** active catalogue products (**536** variants), **65** have valid published primary imagery (`image_readiness = READY`) and **35** await imagery (`COMING_SOON`).
- Only **10** `READY` products (all in `AUREN Clothing`, holding **1159** total stock units) are currently `APPROVED` and purchasable.
- All **55** remaining `READY` products (**371** active variants) fall into **Group A — Approval and inventory required**: every one has `approval_status = COMING_SOON` and `stock_quantity = 0` across all active variants.
- No products fall into Group B (approval-only), Group C (inventory-only), or Group D (data inconsistencies).
- **Recommendation:** All 55 blocked `READY` products require `INVENTORY REQUIRED` (verified stock onboarding) followed by `CURATOR`/`ADMIN` approval via `POST /api/v1/curation/products/{product_id}/review`.

---

## 2. Live Database Baseline

- **SQLite Integrity:** `ok`
- **Products:** `100` (`100` active)
- **Variants:** `536`
- **Product Images:** `105` (`65` primary)
- **Image-Readiness Split:** `65` `READY` / `35` `COMING_SOON`
- **Commercial Split:** `10` `AVAILABLE` / `55` `READY`-blocked / `35` `COMING_SOON`

---

## 3. Department-Level Breakdown

| Department | Total Products | READY & Purchasable | READY & Blocked | COMING_SOON | Active Variants | Current Total Stock |
|---|---:|---:|---:|---:|---:|---:|
| AUREN Clothing | 35 | 10 | 25 | 0 | 282 | 1159 |
| AUREN Rituals | 20 | 0 | 6 | 14 | 33 | 0 |
| AUREN Form | 5 | 0 | 5 | 0 | 44 | 0 |
| AUREN Footwear | 10 | 0 | 10 | 0 | 100 | 0 |
| AUREN Accessories | 30 | 0 | 9 | 21 | 77 | 0 |

---

## 4. Purchase-Flow Validation & Administrative Workflow Gaps

1. **Purchase Path (`Product listing → Product detail → Variant selection → Add to cart → Checkout → Order creation`):**
   - `cart_service.py` (`add_to_cart` / `update_item`) enforces `Product.is_active == True`, `Product.approval_status == "APPROVED"`, `ProductVariant.is_active == True`, and `ProductVariant.stock_quantity >= quantity`.
   - `order_service.py` (`checkout`) enforces `Product.approval_status == "APPROVED"` and executes an atomic conditional update `ProductVariant.stock_quantity >= ci.quantity`.
2. **Existing Approval API:** `POST /api/v1/curation/products/{product_id}/review` (`CURATOR` / `ADMIN` role required) handles product approval transitions.
3. **Missing Inventory Receiving API:** No dedicated administrative REST endpoint currently exists in `backend/app/commerce/routers/` to receive stock or increment `ProductVariant.stock_quantity` for newly onboarded SKUs.

---

## 5. Product-Level Onboarding Table (All 55 Blocked READY Products)

| # | Slug | Department | Category | Price (INR) | Active Variants | Total Stock | Blockers | Recommendation |
|---:|---|---|---|---:|---:|---:|---|---|
| 1 | `brushed-flannel-work-shirt` | AUREN Clothing | Shirts | ₹5,700 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 2 | `crisp-broadcloth-dress-shirt` | AUREN Clothing | Shirts | ₹5,400 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 3 | `relaxed-linen-camp-shirt` | AUREN Clothing | Shirts | ₹5,200 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 4 | `long-sleeve-heavy-jersey-tee` | AUREN Clothing | T-shirts | ₹3,900 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 5 | `mercerised-cotton-mock-neck` | AUREN Clothing | T-shirts | ₹4,200 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 6 | `pique-polo-shirt` | AUREN Clothing | T-shirts | ₹4,600 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 7 | `relaxed-pocket-tee` | AUREN Clothing | T-shirts | ₹3,300 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 8 | `relaxed-chino-trouser` | AUREN Clothing | Trousers | ₹6,300 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 9 | `tailored-cavalry-twill-trouser` | AUREN Clothing | Trousers | ₹10,200 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 10 | `wide-leg-linen-trouser` | AUREN Clothing | Trousers | ₹8,500 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 11 | `ecru-bull-denim-jean` | AUREN Clothing | Denim | ₹8,400 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 12 | `pleated-wide-denim-trouser` | AUREN Clothing | Denim | ₹9,200 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 13 | `raw-rinse-cropped-jean` | AUREN Clothing | Denim | ₹8,400 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 14 | `relaxed-tapered-selvedge-denim` | AUREN Clothing | Denim | ₹10,100 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 15 | `double-breasted-wool-overcoat` | AUREN Clothing | Outerwear | ₹26,000 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 16 | `technical-waxed-field-jacket` | AUREN Clothing | Outerwear | ₹16,000 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 17 | `unstructured-wool-blazer` | AUREN Clothing | Outerwear | ₹18,000 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 18 | `cashmere-blend-polo-knit` | AUREN Clothing | Knitwear | ₹12,500 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 19 | `fine-merino-cardigan` | AUREN Clothing | Knitwear | ₹10,600 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 20 | `merino-sleeveless-vest` | AUREN Clothing | Knitwear | ₹7,200 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 21 | `ribbed-fisherman-rollneck` | AUREN Clothing | Knitwear | ₹11,500 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 22 | `architectural-leather-tote` | AUREN Clothing | Accessories | ₹17,800 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 23 | `fine-merino-scarf` | AUREN Clothing | Accessories | ₹4,700 | 3 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 24 | `minimal-cardholder` | AUREN Clothing | Accessories | ₹3,200 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 25 | `structured-wool-cap` | AUREN Clothing | Accessories | ₹3,100 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 26 | `daily-facial-cleanser` | AUREN Rituals | Skincare | ₹1,400 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 27 | `exfoliating-facial-treatment` | AUREN Rituals | Skincare | ₹1,900 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 28 | `facial-serum` | AUREN Rituals | Skincare | ₹2,200 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 29 | `hydrating-face-moisturiser` | AUREN Rituals | Skincare | ₹1,700 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 30 | `matte-styling-clay` | AUREN Rituals | Hair Styling | ₹1,300 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 31 | `precision-beard-trimmer` | AUREN Rituals | Grooming Tools | ₹5,200 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 32 | `anatomical-brief` | AUREN Form | Underwear | ₹1,400 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 33 | `classic-woven-boxer` | AUREN Form | Underwear | ₹1,700 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 34 | `everyday-trunk` | AUREN Form | Underwear | ₹1,600 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 35 | `premium-boxer-brief` | AUREN Form | Underwear | ₹1,600 | 12 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 36 | `premium-cotton-undershirt` | AUREN Form | Underwear | ₹1,800 | 8 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 37 | `leather-low-top-sneaker` | AUREN Footwear | Sneakers | ₹13,900 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 38 | `minimal-leather-sneaker` | AUREN Footwear | Sneakers | ₹14,500 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 39 | `retro-runner-sneaker` | AUREN Footwear | Sneakers | ₹15,500 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 40 | `suede-court-sneaker` | AUREN Footwear | Sneakers | ₹14,900 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 41 | `minimal-derby-shoe` | AUREN Footwear | Loafers & Dress Shoes | ₹19,500 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 42 | `penny-loafer` | AUREN Footwear | Loafers & Dress Shoes | ₹18,500 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 43 | `suede-driving-loafer` | AUREN Footwear | Loafers & Dress Shoes | ₹15,900 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 44 | `leather-chelsea-boot` | AUREN Footwear | Boots & Sandals | ₹21,500 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 45 | `minimal-leather-sandal` | AUREN Footwear | Boots & Sandals | ₹9,800 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 46 | `suede-chukka-boot` | AUREN Footwear | Boots & Sandals | ₹18,900 | 10 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 47 | `compact-sling-bag` | AUREN Accessories | Bags & Carry | ₹9,800 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 48 | `everyday-leather-backpack` | AUREN Accessories | Bags & Carry | ₹22,500 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 49 | `minimal-crossbody-bag` | AUREN Accessories | Bags & Carry | ₹12,500 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 50 | `structured-leather-tote` | AUREN Accessories | Bags & Carry | ₹18,500 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 51 | `travel-organiser-pouch` | AUREN Accessories | Bags & Carry | ₹7,200 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 52 | `weekender-duffel` | AUREN Accessories | Bags & Carry | ₹26,500 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 53 | `cashmere-blend-scarf` | AUREN Accessories | Everyday Accessories | ₹7,800 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 54 | `leather-gloves` | AUREN Accessories | Everyday Accessories | ₹6,800 | 6 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |
| 55 | `merino-wool-scarf` | AUREN Accessories | Everyday Accessories | ₹4,600 | 2 | 0 | `approval_status=COMING_SOON, zero_stock_across_all_active_variants` | INVENTORY REQUIRED |

---

## 6. Variant-Level Stock Analysis & Recommended Onboarding Sequence

- **Variant Stock Gap:** All **371** active variants across the **55** blocked `READY` products currently have `stock_quantity = 0` (exact per-variant IDs and SKUs are recorded in `docs/inventory-approval-onboarding-audit-results.json`).
- **Recommended Sequence:**
  1. Build/authorise a controlled administrative inventory-receiving workflow (`CURATOR`/`ADMIN` RBAC + audit log) to record confirmed stock quantities per variant SKU.
  2. Onboard verified stock first for the **25** blocked `AUREN Clothing` products and **10** `AUREN Footwear` products (all 35 already have complete category photography), then **9** `AUREN Accessories`, **6** `AUREN Rituals`, and **5** `AUREN Form` products.
  3. Approve each stocked product via `POST /api/v1/curation/products/{product_id}/review` so `availability_state` and `is_purchasable` transition legitimately without bypassing purchase validation.

---

## 7. Risks & Unresolved Questions

- **Supplier Confirmation:** None of the 55 blocked products have confirmed supplier/warehouse stock counts in the database yet; stock quantities must not be assumed or fabricated.
- **Operational Tooling:** An audited admin inventory-receiving endpoint is required before non-seed commercial stock onboarding can occur through the API.
