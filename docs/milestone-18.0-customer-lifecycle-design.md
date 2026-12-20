# AUREN 18.0 — Orders & Ownership Lifecycle Design

## 1. Closed-Loop Lifecycle

`Order Placed` → `Simulated Payment (SIMULATED_PAID)` → `Fulfilment` → `Delivered (DELIVERED)` → **Customer Ownership Confirmation** → `Digital Wardrobe (wardrobe_items)` → `Personal Stylist` → `Post-Purchase Care`

## 2. Rules & Model Reuse

- **Never Auto-Add Undelivered / Cancelled Items**: Only items on orders with `status == "DELIVERED"` belonging to the authenticated `customer_id` are eligible for ownership confirmation.
- **Explicit Customer Action**: On `/account/orders` (and `/orders/[orderNumber]` when `DELIVERED`), display `"Confirm & Add to Wardrobe"` per eligible item.
- **Model Reuse**: Reuse `Order`, `OrderItem`, and `WardrobeItem` (adding an optional `source_order_item_id` reference or deduplicating by `(customer_id, product_id, variant_label)` without duplicate wardrobe tables).
- **Downstream Activation**: Once confirmed in `wardrobe_items`, the piece automatically participates in `Personal Stylist` outfit generation, `3D Virtual Try-On` pairing, and `Post-Purchase Care` reminders.
