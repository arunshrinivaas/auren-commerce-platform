# AUREN — Fit & Size Guidance Implementation

## 1. Architecture Overview

Milestone 2 implements a product-specific, deterministic Fit & Size Guidance system across the AUREN backend (`FastAPI`, `SQLAlchemy async`, `SQLite`) and storefront (`Next.js App Router`, `React`, `TypeScript`).

### Backend Components
- **Migration `009_fit_and_size_guidance`** (`backend/app/commerce/migrations/runner.py`):
  - Adds the `product_fit_guides` table with unique `product_id` foreign key (`CASCADE`), `fit_classification`, `sizing_system`, JSON `garment_measurements_json`, `cut_and_fit_notes`, and `is_verified_garment_chart`.
- **ORM Model** (`backend/app/commerce/models/fit.py`, exported in `backend/app/commerce/models/__init__.py`):
  - `ProductFitGuide` linked 1:1 to `Product`.
- **Schemas** (`backend/app/commerce/schemas/fit.py`):
  - `ProductFitGuideOut`, `SizeChartRowOut`, `MeasurementInstructionOut`, `ReviewFitConsensusOut`, `FitRecommendationIn`, `FitRecommendationOut`.
- **Deterministic Fit Engine & Service** (`backend/app/commerce/services/fit_service.py`):
  - `get_product_fit_guide(db, product_slug)`: Resolves department/category-specific sizing (`ALPHA`, `WAIST_IN`, `UK_FOOTWEAR`, `UNDERWEAR_WAIST`, `ONE_SIZE`), real variant stock from `ProductVariant`, `ProductFitGuide` overrides, `How to Measure` instructions, and aggregated `PUBLISHED` non-demo review fit feedback (`RUNS_SMALL`, `TRUE_TO_SIZE`, `RUNS_LARGE`).
  - `recommend_fit(db, product_slug, payload, customer)`: Deterministically computes `recommended_size`, `alternative_size`, `confidence` (`HIGH`, `MEDIUM`, `INSUFFICIENT_DATA`), and `explanation` using voluntary measurements or consented AES-256-GCM encrypted `CustomerMeasurementProfile` records (`use_saved_profile: true`). Never recommends out-of-stock sizes on live products, never fabricates garment measurements (`has_verified_garment_chart = false`, `garment_chart = []`), and labels planned sizes on `coming_soon` items as concept previews.
- **API Endpoints** (`backend/app/commerce/routers/fit.py`, registered in `backend/app/commerce/routers/__init__.py`):
  - `GET /api/v1/products/{slug}/fit-guide`
  - `POST /api/v1/products/{slug}/fit-recommendation`

### Frontend Components
- **TypeScript Types** (`frontend/types/commerce.ts`):
  - `SizeChartRow`, `MeasurementInstruction`, `ReviewFitConsensus`, `ProductFitGuide`, `FitRecommendationResult`.
- **API Client** (`frontend/lib/api-client.ts`):
  - `commerceApi.getFitGuide(slug)` and `commerceApi.getFitRecommendation(slug, payload)`.
- **PDP Drawer UI** (`frontend/components/product/FindYourFitDrawer.tsx`) & **PDP Integration** (`frontend/components/product/ProductPurchasePanel.tsx`):
  - Adds a `Size Guide` (`data-testid="open-size-guide"`) trigger beside the Size selector.
  - Displays `Size Chart & Fit` (silhouette badge, cut notes, body measurement guidance table in cm, live stock/planned status, `How to Measure` instructions, and verified review fit feedback) and `Find Your Fit` (cm input form, deterministic recommendation card, and one-click size selection).

## 2. Privacy & Data Integrity Guarantees
- **No fabricated garment charts**: `has_verified_garment_chart` remains `false` and `garment_chart` remains `[]` unless verified garment measurements exist.
- **Zero client-side measurement persistence**: Measurements entered in `Find Your Fit` are sent directly to `POST /api/v1/products/{slug}/fit-recommendation` over HTTPS/JSON and are never written to `localStorage`, `sessionStorage`, URLs, or AI/analytics pipelines.
- **Saved profile consent**: Reading saved measurements (`use_saved_profile: true`) requires an active `MEASUREMENT_STORAGE` consent and decrypts the AES-256-GCM payload server-side only.
- **Recovery Agent isolation**: No files in `backend/app/agents/`, `backend/app/tools/`, or `recovery.db` were modified.
