# AUREN — Fit & Size Guidance Architecture Audit

## 1. Reusable Existing Infrastructure
1. **Products & Variants** (`backend/app/commerce/models/catalog.py`):
   - `Product.fit_notes` stores garment fit guidance; `ProductVariant.size` and `stock_quantity` provide authoritative live availability across:
     - Clothing: `XS–XXL` (`Shirts`, `T-shirts`, `Outerwear`, `Knitwear`), `28–36` (`Trousers`, `Denim`), `OS` (`Accessories`).
     - Form Underwear: `S–XL` (`Underwear`).
     - Footwear: `UK 7–UK 11` (`Sneakers`, `Loafers & Dress Shoes`, `Boots & Sandals`).
2. **Department Extension Specs** (`backend/app/commerce/models/department_specs.py`):
   - `ProductApparelSpec` (`fit_profile`, `silhouette`, `gsm_weight`) exists in the schema (currently `0` rows).
3. **Encrypted Measurements & Consent** (`backend/app/commerce/models/privacy.py`, `backend/app/commerce/services/privacy_service.py`, `backend/app/core/encryption.py`):
   - `CustomerMeasurementProfile` uses `AES-256-GCM` with AAD binding and `CustomerConsent` (`MEASUREMENT_STORAGE`), validating cm bounds (`10.0–300.0 cm`) without logging plaintext.
4. **Verified Review Fit Feedback** (`backend/app/commerce/models/reviews.py`, `review_service.py`):
   - `ProductReview.fit_feedback` (`RUNS_SMALL`, `TRUE_TO_SIZE`, `RUNS_LARGE`) aggregates over `status == "PUBLISHED"` (and `is_demo == False` in production).

## 2. Identified Gaps
1. No structured `product_size_guides` / category measurement rules exist to map body or garment measurements (cm) to available product variants.
2. No deterministic Fit Recommendation Engine exists (`High` / `Medium` / `Insufficient Data` confidence, strictly respecting available in-stock variants for `APPROVED` products and never fabricating measurements).
3. `ProductPurchasePanel.tsx` has no `"Size Guide / Find Your Fit"` drawer or modal next to the size selector.
4. No public `GET /api/v1/products/{slug}/fit-guide` or `POST /api/v1/products/{slug}/fit-recommendation` endpoints exist.
