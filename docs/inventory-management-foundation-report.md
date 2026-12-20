# AUREN — Inventory Management Foundation (Milestone 1) Report

**Status:** `IMPLEMENTATION_COMPLETE`  
**Date:** 2026-12-20  
**Machine-Readable Results:** `docs/inventory-management-foundation-results.json`

---

## 1. Database Migration & Immutable Ledger

- **Migration:** `027_inventory_ledger` registered in `backend/app/commerce/migrations/runner.py` and applied cleanly to `backend/auren_commerce.db`.
- **Model:** `InventoryMovement` (`backend/app/commerce/models/inventory.py`), capturing `id`, `product_id`, `variant_id`, `sku`, `movement_type`, `quantity_change`, `previous_stock_quantity`, `resulting_stock_quantity`, `reason`, `actor_id`, `idempotency_key` (unique partial index `ix_inventory_movements_idem`), and `created_at`.
- **Append-Only Enforcement:** Enforced at both the SQLite layer (`trg_inventory_movements_no_update`, `trg_inventory_movements_no_delete`) and SQLAlchemy ORM layer (`before_update`, `before_delete` listeners).

---

## 2. Secured Inventory API & Commercial-State Separation

- **Authorization:** All endpoints in `backend/app/commerce/routers/inventory.py` enforce `require_roles("CURATOR", "ADMIN")` (`401` unauthenticated, `403` for `CUSTOMER`).
- **Endpoints:**
  - `GET /api/v1/admin/inventory` — Searchable variant stock overview (`q`, `department`, `stock_filter`) + recent ledger movements.
  - `GET /api/v1/admin/inventory/movements` — Ledger query by `variant_id`.
  - `POST /api/v1/admin/inventory/receive` — Validates `quantity > 0` and `reason`, checks `idempotency_key` (`409` on conflict, `idempotent_replay=true` on identical replay), atomically executes `UPDATE product_variants SET stock_quantity = stock_quantity + :qty RETURNING stock_quantity`, and appends `InventoryMovement` inside one transaction (rolling back stock updates on ledger failure).
- **Commercial Separation:** Receiving stock never alters `Product.approval_status`, `availability_state`, `is_purchasable`, or `COMING_SOON` status, and `cart_service.py` / `order_service.py` validation rules remain unchanged.

---

## 3. Administrative Inventory Interface

- **Route:** `/atelier/inventory` (`frontend/app/atelier/inventory/page.tsx` + `frontend/components/atelier/InventoryManagementWorkspace.tsx`).
- **Capabilities:** Product/SKU search, department and stock filters, variant table (Product, SKU, Department, Colour & Size, Current Stock, Commercial State), inline Receive Stock form with validation and idempotency key, and Recent Stock Movement Ledger table in AUREN's `#F7F6F3` / `#EAE8E2` / `#111111` editorial style.

---

## 4. Verification & Live Database Preservation

- **Backend Pytest (`test_inventory_foundation.py` + regression suites):** **17 passed** (`0` failed), covering authorization (`401`/`403`/`200`), invalid variant (`404`), invalid quantity (`422`), idempotent replay & conflict (`409`), concurrent receipts, atomic rollback on ledger failure, ledger immutability, and `COMING_SOON` cart protection.
- **Frontend Checks:** `npx tsc --noEmit` passed, `npm run lint` passed (`0` errors, `13` pre-existing warnings), and `npm run build` passed (including `/atelier/inventory`).
- **Live Database Preserved:** `PRAGMA integrity_check = ok`, `100` products, `536` variants, `105` `product_images`, `1,159` total stock, `10` `APPROVED`, `90` `COMING_SOON`, `0` `inventory_movements`.
