# AUREN — Milestone 17.2B Product Availability Report

## 1. Implementation

- **`frontend/components/product/ProductCard.tsx`**:
  - Preserved `"By Enquiry"` (`data-testid="unavailable-badge"`) when `isComingSoon || !product.in_stock`.
  - Added understated `"Ready to Ship"` badge (`data-testid="ready-to-ship-badge"`) strictly when `!isComingSoon && product.in_stock && product.is_purchasable` (derived from authoritative backend API fields).

## 2. Verification

- Playwright `e2e/milestone-17.2-polish.spec.ts` (`17.2B`): **PASSED (1.0s)** — verified `/shop?ready_to_ship=true` shows `Ready to Ship` with `0` `By Enquiry` badges, and `/category/shirts` displays both without contradiction.
