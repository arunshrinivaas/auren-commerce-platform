# AUREN Milestone 14.4 — Commerce Intelligence Privacy & Commercial Integrity Audit

## 1. Commercial Integrity Guarantees

- **Purchasability Contract**: Only `Product.is_active == True`, `approval_status == "APPROVED"`, `not is_coming_soon`, and `available_stock > 0` products are recommended for immediate purchase.
- **No Cart Mutations**: `GET /api/v1/commerce-intelligence/cart-insights` is strictly read-only (`serialize_cart`), never adding items, changing quantities, or altering checkout prices.
- **Honest Replenishment**: `get_post_purchase_insights` restricts replenishment candidates strictly to purchased items with a verified `ProductRitualSpec` and never invents depletion dates or suggests replacing durable garments.
- **Synthetic Review Isolation**: Commerce Intelligence does not use synthetic demo reviews as recommendation signals.

## 2. Privacy & Consent

- Customer preference exclusions (`excluded_categories`, `excluded_product_ids`, `budget_max_paise`) are enforced across discovery and outfit completion.
- All post-purchase endpoints require authenticated `Customer` ownership (`Order.customer_id == customer.id`).
- Private wardrobe items are never exposed to other customers.
