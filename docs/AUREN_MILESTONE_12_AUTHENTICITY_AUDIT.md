# AUREN — Milestone 12: Customer-Facing Authenticity Audit

## 1. Audit Scope

Audited all frontend routes (`frontend/app/**`), shared UI components (`frontend/components/**`), and customer-facing backend services (`review_service.py`, `catalog_service.py`, `order_service.py`, `fit_service.py`, `rag/`) for prototype, testing, synthetic, or placeholder terminology.

## 2. Key Findings

1. **Reviews & Ratings (Critical)**:
   - `AUREN_ENABLE_DEMO_REVIEWS` defaulted to `"true"` in non-production environments, causing `GET /api/v1/products/{slug}/reviews` to return `10` `SYNTHETIC_DEMO` reviews per product and `ReviewsAndQuestions.tsx` to display `DEMO REVIEWS`, `Demo` badges, synthetic disclosures, and synthetic reviewer names/averages.
2. **Product Availability & Gallery Placeholders**:
   - `ProductCard.tsx`, `ProductGallery.tsx`, `ProductPurchasePanel.tsx`, `ProductDetailView.tsx`, `WishlistPageClient.tsx`, `ComparePageClient.tsx`, `RecentlyViewedSection.tsx`, `ConciergeClient.tsx`, and `catalog_service.py` exposed `"Design Preview"`, `"Currently unavailable"`, and `"Design preview placeholder"` copy.
3. **Checkout & Footer Copy**:
   - `checkout/page.tsx`, `orders/[orderNumber]/page.tsx`, and `Footer.tsx` exposed `"Simulated Development Checkout"`, `"Place Simulated Order"`, `"Total Paid (Simulated)"`, and `"Simulated Checkout Environment"`.
4. **Unfulfilled Product Workflow**:
   - Unfulfilled products (`approval_status == 'COMING_SOON'`) had a dead disabled `"Currently Unavailable"` button instead of a discreet `"Enquire about this piece"` client enquiry workflow.

## 3. Remediation Plan

- Default `AUREN_ENABLE_DEMO_REVIEWS` to `"false"` and remove all Demo Reviews UI from `ReviewsAndQuestions.tsx`, replacing the empty state with `"Be the first to share your experience."`.
- Replace `"Design Preview"` / `"Currently unavailable"` customer-facing strings with `"By Enquiry"` / `"Studio Reference"` / refined archival presentation while keeping cart/checkout strictly blocked for unfulfilled items.
- Add `product_enquiries` table (migration `015`) + `POST /api/v1/products/{slug}/enquire` + `GET /api/v1/admin/enquiries` and wire `"Enquire about this piece"` into `ProductPurchasePanel.tsx`.
