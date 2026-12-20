# AUREN Milestone 14.3 — Personalisation Engine Architecture

## 1. Preference vs. Behavioural Separation

- **Explicit Preferences (`CustomerPersonalisationProfile`)**: Customer-authored categories, colours, styles, fits, occasions, budget bounds (`budget_min_paise`, `budget_max_paise`), and exclusions. Inferred signals never overwrite explicit preferences.
- **Behavioural Signals (`BehaviouralEventModel`)**: Recorded only when `BEHAVIOURAL_PERSONALISATION` consent is active. Deduplicated via `(customer_id, dedup_key)` and bounded by `expires_at` retention.

## 2. Deterministic Weighted Scoring

Configurable default weights:
- Explicit preferences: `0.35`
- Wishlist & saved outfits: `0.25`
- Purchase history: `0.20`
- Recent browsing & consented events (with exponential recency decay): `0.10`
- Contextual relevance (current department/category/product): `0.10`

Filters & safeguards:
- Excludes inactive, `COMING_SOON`, or out-of-stock products from purchase recommendations.
- Enforces `excluded_categories`, `excluded_product_ids`, and `budget_max_paise`.
- Applies category diversity capping so recommendations span complementary categories.
- Falls back to curated active best-available items on cold start.
- Returns human-readable `reasons` distinguishing explicit preferences from behavioural signals.
