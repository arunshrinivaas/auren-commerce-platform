# AUREN — Full Catalogue Launch Report (Activation Blocked on 90/100 SKUs)

## 1. Launch Decision: **HOLD / BLOCKED FOR 90 COMING_SOON SKUS**
Per Milestone 8 acceptance rules, **only the 10 commercially verified Clothing products remain `APPROVED` and purchasable**. The remaining **90 `COMING_SOON` products were NOT activated** because doing so without confirmed inventory/supplier allocation and verified product photography would violate commercial integrity rules.

## 2. Acceptance Criteria Scorecard

| Acceptance Criterion | Target | Observed | Status |
|---|---:|---:|:---:|
| Total products | 100 | 100 | PASS |
| Active and approved products | 100 | 10 | **BLOCKED (90 Coming Soon)** |
| Coming Soon products | 0 | 90 | **BLOCKED** |
| Products with valid selling prices | 100 | 100 | PASS |
| Products with verified fulfilment | 100 | 10 | **BLOCKED (90 have 0 stock / no supplier allocation)** |
| Duplicate SKUs | 0 | 0 | PASS |
| Verified primary product photography | 100 | 21 (10 prod + 11 concept) | **BLOCKED (79 missing files)** |
| Backend test failures | 0 | 0 (`49 passed`) | PASS |
| TypeScript & ESLint errors | 0 | 0 | PASS |

## 3. Required Operator Actions Before Re-Attempting Activation
1. **Confirm Physical Stock or Supplier Allocation**: Provide verified `stock_quantity` or supplier allocation quantities and lead times for each of the 90 SKUs listed in `docs/AUREN_100_PRODUCT_ACTIVATION_AUDIT.csv`.
2. **Supply Product Photography**: Generate/upload verified 3:4 product images for the 79 SKUs with `image_exists_on_disk = False` (and replace concept-only images on the 11 Form/Rituals SKUs).
3. **Confirm Shipping, Tax & Return Policies**: Supply shipping weights/dimensions, GST/tax classifications, and return eligibility per department/SKU.
