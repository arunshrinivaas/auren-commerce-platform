# AUREN Milestone 14.3 — Architecture Audit

## 1. Reusable Models & Services

- **Customer & Auth**: `Customer` (`models/customer.py`), `get_current_customer`, `get_optional_customer` (`routers/deps.py`).
- **Consent & Privacy**: `CustomerConsent`, `ConsentAuditLog` (`models/privacy.py`), `privacy_service.update_consent`. Adding `PERSONALISATION` and `BEHAVIOURAL_PERSONALISATION` to `ConsentTypeLiteral` (`schemas/privacy.py`).
- **Wishlist & Saved Outfits**: `SavedCollection`, `SavedCollectionItem` (`models/wishlist.py`), `WardrobeOutfitModel`, `WardrobeItemModel` (`models/wardrobe.py`).
- **Purchase History**: `Order`, `OrderItem` (`models/order.py`).
- **Browsing & Discovery**: `RecentlyViewedItem`, `ComparisonItem` (`models/discovery.py`).
- **Fit Profile Reference**: `CustomerMeasurementProfile` (`models/privacy.py`) — referenced by active status/ID only; raw measurements are never read or exposed by personalisation.
- **Unified Assistant**: `backend/app/commerce/intelligence/assistant.py` (`run_unified_assistant`).

## 2. Gaps Identified

1. No structured `CustomerPersonalisationProfile` supporting categories, colours, styles, fits, occasions, budget range, and negative exclusions (`excluded_categories`, `excluded_product_ids`).
2. No consented, deduplicated `BehaviouralEventModel` store with retention expiry and opt-out/deletion controls.
3. No deterministic, explainable weighted scoring engine (`35%` explicit, `25%` wishlist/saved outfits, `20%` purchases, `10%` recent browsing, `10%` contextual relevance) with recency decay, category diversity, budget filtering, and cold-start fallback.
