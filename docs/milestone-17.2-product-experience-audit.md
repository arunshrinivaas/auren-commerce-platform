# AUREN — Milestone 17.2 Product Experience Audit

## 1. Product Detail Page (`ProductDetailView.tsx`, `ProductPurchasePanel.tsx`)

- **Verified Strengths**:
  - Multi-angle `ProductGallery` with lightbox, colour-matched imagery for primary colourways, and honest Studio Reference fallback for secondary colourways.
  - Size & variant selection with stock counts (`{maxStock} available ({sku})`), disabled/strikethrough out-of-stock sizes, Size Guide / Fit Intelligence drawer, `"Ask AUREN Assistant about Fit, Styling or Care"`, `"Shipping & Returns"` disclosure (`₹99` standard, free above `₹2,999`, `14`-day unworn return policy), `<CompleteTheLook />`, `<RecentlyViewedSection />`, and `<ReviewsAndQuestions />`.

## 2. Catalogue & Product Quality Findings

- **Gap — Secondary Colourway Photography on Approved RTW (`PE-01`, P1)**: All `10` approved RTW products have `2–3` colourways (`22` total colourways), but only `10/22` colourways (`1` per product) have dedicated `product_images` rows; `12/22` secondary colourways show the Studio Reference fallback.
- **Gap — `67` `COMING_SOON` Products Missing Primary Images (`PE-02`, P1)**: Tracked in `docs/milestone-16.1-image-completion-backlog.md` (`13` Clothing, `10` Footwear, `14` Rituals, `30` Accessories); currently rendered with honest `"Archival Specification — By Enquiry"` plates.
- **Gap — No Direct `"Add to Bag"` from `/wishlist` or `/compare` (`PE-03`, P2)**: `WishlistPageClient.tsx` and `ComparePageClient.tsx` do not include a size-selector + `"Add to Bag"` action, requiring an extra navigation step to the PDP.
