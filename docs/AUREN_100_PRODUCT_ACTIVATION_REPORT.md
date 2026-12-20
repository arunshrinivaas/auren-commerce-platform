# AUREN — 100-Product Commercial Activation Audit Report

## 1. Baseline Inventory (`backend/auren_commerce.db`)
- **Pre-Audit WAL Backup**: `backups/auren_commerce_20261216T181232Z.db` (`PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check` clean)
- **Migration Version**: `13` (`013_concierge_memory`)
- **Total Products**: `100` across 5 departments:
  - `clothing`: `35` (`10 APPROVED`, `25 COMING_SOON`)
  - `form`: `5` (`0 APPROVED`, `5 COMING_SOON`)
  - `rituals`: `20` (`0 APPROVED`, `20 COMING_SOON`)
  - `footwear`: `10` (`0 APPROVED`, `10 COMING_SOON`)
  - `accessories`: `30` (`0 APPROVED`, `30 COMING_SOON`)
- **Total Variants**: `536` (`0` duplicate SKUs, `0` products with `price_paise <= 0`)
- **In-Stock Variants (`stock_quantity > 0`)**: `89` (all belonging to the `10 APPROVED` Clothing products; `0` of the `447` variants on `COMING_SOON` products have `stock_quantity > 0`).
- **Primary Image Coverage on Disk**: `21 / 100` (`10` approved production photos + `11` concept-study images in Form/Rituals); **`79 / 100` missing product image files on disk**.

## 2. Commercial Readiness Findings & Blockers
Per Milestone 8 strict instructions (*do not fabricate stock, supplier allocations, specifications, or product photography*):
1. **10 Approved Clothing Products — READY & ACTIVE**:
   - Have confirmed physical inventory (`89` variants with `stock_quantity > 0`), valid selling prices, unique SKUs, and verified studio photography on disk.
2. **90 Coming Soon Products — BLOCKED FROM ACTIVATION**:
   - **Zero Stock & No Supplier Allocation**: `0` physical stock and `0` confirmed supplier allocation / lead-time records exist in the database for all 90 products (`447` variants).
   - **Missing Production Photography**: `79` products lack primary image files on disk (`25` Clothing, `30` Accessories, `10` Footwear, `14` Rituals); `11` products (`5` Form, `6` Rituals) have concept-study previews only.
   - **Missing Operational Metadata**: Shipping weight/dimensions, per-SKU tax classification, and return eligibility are not recorded in the database (`NOT_SPECIFIED`).

Full per-product and per-variant breakdown (all 536 rows) is recorded in `docs/AUREN_100_PRODUCT_ACTIVATION_AUDIT.csv`.
