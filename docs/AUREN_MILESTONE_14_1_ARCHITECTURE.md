# AUREN Milestone 14.1 — Native Storefront Intelligence Architecture

## 1. Architectural Principle

Milestone 14.1 embeds AUREN's five Intelligence capabilities directly into existing customer-facing commerce journeys while keeping all backend agents, APIs, databases, and Intelligence Gateway boundaries unchanged.

## 2. Storefront Integration Architecture

- **Product Detail Page (`ProductDetailView`, `ProductPurchasePanel`)**:
  - `FitRecommendationPanel` sits inline beneath the size selector, providing one-click `"Find my size"` via `commerceApi.fitIntelligenceRecommend`, size application, measurement profile status, and Custom Fit links (`/form/[slug]`). Guests receive a deterministic fallback prompt to the existing `FindYourFitDrawer`.
  - `CompleteTheLook` renders curated purchasable complementary pieces from the live catalogue and embeds `"Visualise this Look"` (`commerceApi.visualizerGenerate` + `saveVisualization`) inline without leaving the PDP.
- **Shop & Category Discovery (`app/shop/page.tsx`)**:
  - `StylistRecommendationSection` renders a restrained 4-item `"Recommended for Your Style"` strip using deterministic catalogue queries (zero per-card LLM calls) and links to `/account/wardrobe`.
- **Customer Account (`app/account/page.tsx`, `app/account/wardrobe/page.tsx`, `app/account/orders/page.tsx`)**:
  - `/account/wardrobe` hosts `WardrobeStylistBar` (`"Style my Wardrobe"` + `"Visualise this Combination"`) above `WardrobeWalkInCloset`.
  - `/account/orders` hosts `PostPurchaseCareWorkspace` (purchased items, verified care specs, Care Assistant, consented `CARE_REMINDERS`, and care history).
  - `/orders/[orderNumber]` links directly to `/account/orders` for garment care & reminders.
- **Wishlist, Comparison & Cart**:
  - `WishlistPageClient` and `app/cart/page.tsx` reuse `CompleteTheLook` for complementary discovery.
  - `ComparePageClient` includes a `Verified Sizing & Availability Summary` strip using catalogue size lists without exposing private measurements.
- **Navigation (`Header.tsx`, `Footer.tsx`)**:
  - Primary navigation remains strictly commercial (`New Arrivals`, `Clothing`, `Footwear`, `Accessories`, `Form`, `Rituals`).
  - Footer removes all standalone `/intelligence/*` links and surfaces `/account/wardrobe`, `/account/orders`, and `/wishlist`.
  - Standalone `/intelligence/*` routes remain live for backward compatibility.
