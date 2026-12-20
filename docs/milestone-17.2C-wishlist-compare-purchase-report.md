# AUREN — Milestone 17.2C Wishlist & Compare Direct Purchase Report

## 1. Implementation

- **`frontend/components/product/QuickAddToBagControl.tsx`** + `commerceApi.getProduct(slug)`:
  - Shared direct-purchase control reusing `useCart().addItem(selectedVariantId, 1)` and backend inventory validation.
  - Disables out-of-stock variants, requires valid variant selection before `"Add to Bag"`, prevents duplicate submissions while pending, renders `"Available by client enquiry"` for non-purchasable items, and surfaces inline success/error feedback.
- **`frontend/components/wishlist/WishlistPageClient.tsx` & `frontend/components/discovery/ComparePageClient.tsx`**:
  - Integrated `<QuickAddToBagControl />` into both Wishlist cards and Compare columns.

## 2. Verification

- Playwright `e2e/milestone-17.2-polish.spec.ts` (`17.2C`): **PASSED (1.7s)** — verified disabled state before selection, direct Add to Bag from `/wishlist` (`1440×900`) and `/compare` (`390×844`), `"Added to Bag"` confirmation, and `0` mobile horizontal overflow.
