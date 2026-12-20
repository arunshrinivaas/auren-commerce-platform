# AUREN Milestone 14.4 — Commerce Intelligence Architecture

## 1. Unified Commerce Intelligence Layer

Built in `backend/app/commerce/services/commerce_intelligence_service.py` and exposed at `/api/v1/commerce-intelligence`:
- `GET /discover` — similar, alternative (more affordable), cross-category, occasion, and new-arrival discovery grounded strictly in active, approved, in-stock products.
- `GET /complete-look` — deterministic outfit compatibility across Clothing, Footwear, Accessories, Form, and Rituals, incorporating Wardrobe ownership and budget constraints.
- `GET /cart-insights` — read-only cart analysis (incomplete outfit detection, variant/configuration validation, fit/care hints, complementary suggestions). Never mutates cart state.
- `GET /post-purchase-insights` — authenticated purchase-aware styling, complementary pieces, and honest Rituals replenishment eligibility based strictly on `ProductRitualSpec` (no fabricated depletion dates).

## 2. Unified Assistant Extensions

`backend/app/commerce/intelligence/assistant.py` routes:
- `"alternatives"` / `"more affordable"` → `discover_commerce_products(mode="alternatives")`
- `"complete this outfit under ₹5,000"` → `complete_look_intelligence(max_price_inr=5000)`
- `"replenish"` / `"grooming"` → `get_post_purchase_insights(customer)`
- `"wear with this"` / `"complement this purchase"` → `complete_look_intelligence` + `get_post_purchase_insights`
