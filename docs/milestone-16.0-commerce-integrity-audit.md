# AUREN — Milestone 16.0 Commerce Integrity & Catalogue Audit

## 1. Live Database Snapshot (`backend/auren_commerce.db`)

- **Total Products**: `100` (`clothing`: 35, `accessories`: 30, `rituals`: 20, `footwear`: 10, `form`: 5).
- **Approval & Stock Split**: `10 APPROVED` (`86` variants with `stock_quantity > 0`) and `90 COMING_SOON` (`450` variants with `stock_quantity <= 0`). All `100` products have descriptions, `fabric_and_care`, `fit_notes`, positive prices, and at least 1 variant.
- **Image Coverage**: `61` rows in `product_images` covering `33` products (`0` broken files on disk, `0` shared image paths); `67` products have `0` rows in `product_images` (relying on fallback studio plates).
- **Reviews**: `1,000` rows in `product_reviews` (`is_demo=1, review_origin='SYNTHETIC_DEMO', verified_purchase=0`), properly hidden from customer-facing responses by `enable_demo_reviews=False`. `0` genuine customer reviews exist yet.

## 2. Commerce Integrity Findings

### `CI-01` — Unauthenticated Order Lookup Endpoint (`GET /api/v1/orders/{order_number}`)
- **Relevant Page / Component**: `backend/app/commerce/routers/checkout.py` (`get_order`), `backend/app/commerce/services/order_service.py` (`get_order_by_number`).
- **Actual Observed Behaviour**: `GET /api/v1/orders/{order_number}` accepts any `order_number` without verifying an authenticated `customer_id`, guest cart session, or signed order-lookup token, returning `OrderOut` (email, shipping/billing addresses, line items, totals).
- **Root Cause**: Endpoint has no `customer` dependency or guest-session/order-token check.
- **Business / Customer Impact**: Customer PII exposure risk if an `order_number` is guessed or leaked.
- **Priority**: **P0**
- **Recommended Implementation**: Require either matching `customer.id == order.customer_id` or a short-lived HMAC/signed guest order-receipt token returned at checkout creation.
- **Dependencies**: Update `/orders/[orderNumber]` frontend route to pass session cookie or receipt token.
- **Estimated Effort**: 1 day.

### `CI-02` — 67 of 100 Catalogue Products Missing `product_images` Records
- **Relevant Page / Component**: `product_images` table (`67` `COMING_SOON` products across Clothing, Accessories, Footwear, Rituals).
- **Actual Observed Behaviour**: `33` products have images (`10` approved RTW with 38 images + `23` concept products with 1 image each); `67` products have zero `product_images` rows.
- **Root Cause**: Previous image generation paused due to external image-generation quota limits.
- **Business / Customer Impact**: Limits visual richness and browse confidence across 67% of the catalogue.
- **Priority**: **P1**
- **Recommended Implementation**: Prioritise genuine/concept imagery for the `13` remaining Clothing SKUs first, followed by Footwear (`10`), Rituals (`14`), and Accessories (`30`) as quota permits.
- **Dependencies**: Image generation quota or studio photography.
- **Estimated Effort**: Phased batch work.

### `CI-03` — 90% of Catalogue (`90/100` Products) Non-Purchasable (`COMING_SOON` / `0` Stock)
- **Relevant Page / Component**: `products`, `product_variants` (`450` zero-stock variants).
- **Actual Observed Behaviour**: Only `10` Clothing products are `APPROVED` and purchasable; all Form underwear (`5`), Rituals (`20`), Footwear (`10`), Accessories (`30`), and `25` Clothing products are `"By Enquiry"` (`COMING_SOON`).
- **Root Cause**: Supplier/inventory confirmation is intentionally withheld until commercial sign-off (honest behaviour, not a bug).
- **Business / Customer Impact**: Shoppers browsing Footwear, Accessories, Form, or Rituals from the top nav cannot purchase items in those 4 departments.
- **Priority**: **P1** (Commercial readiness / merchandising clarity)
- **Recommended Implementation**: Add clear department-level `"Ready to Ship"` filter defaults or badges in `/shop` and `/category/[slug]` so shoppers immediately distinguish in-stock RTW from `"By Enquiry"` pieces without fabricating inventory.
- **Dependencies**: Commercial supplier sign-off for activating additional SKUs.
- **Estimated Effort**: 0.5 day (UI filtering) + commercial onboarding.

### `CI-04` — Simulated Payment Boundary & Zero Genuine Customer Reviews
- **Relevant Page / Component**: `place_order` (`payment_status = "SIMULATED_PAID" | "SIMULATED_PENDING"`), `product_reviews`.
- **Actual Observed Behaviour**: Checkout accurately records simulated payment (`PAYMENT PREVIEW NOTICE` shown on `/checkout`). All `1,000` seeded reviews are `SYNTHETIC_DEMO` and excluded (`0` real reviews shown).
- **Root Cause**: Intentional pre-launch boundary (no real payment gateway integrated; no real orders placed by live customers).
- **Business / Customer Impact**: Must remain clearly disclosed until a real payment gateway (e.g., Razorpay/Stripe) is authorised.
- **Priority**: **P2**
- **Recommended Implementation**: Keep `PAYMENT PREVIEW NOTICE` prominent on `/checkout` and `/orders/[orderNumber]`; add a post-delivery `"Leave a Review"` prompt in `/account/orders` for completed orders.
- **Dependencies**: Payment gateway decision (out of scope for free-stack local mode).
- **Estimated Effort**: 0.5 day (post-delivery review CTA).
