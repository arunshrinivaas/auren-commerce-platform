# AUREN — Milestones 18.1–18.4 Frontend Visibility & Integration Audit

**Date**: 2026-12-17  
**Workspace**: `/Users/arun/Documents/Projects/AUREN - ECommerce`  
**Frontend Server**: `next dev` (`Next.js 16.5.2`, `PID 2485/2487`) listening on `http://localhost:3000`  
**Backend Server**: `uvicorn app.main:app --reload` (`PID 2450/33134`) listening on `http://127.0.0.1:8000`  

---

## 1. Root Cause Summary

Both servers are running from the active workspace and serving the latest routes (`200 OK` on `/account`, `/intelligence/tryon`, `/intelligence/wardrobe`, `/products/[slug]`, `/orders/[orderNumber]`). However, a customer browsing the live storefront cannot easily discover or exercise the 18.1–18.4 capabilities due to five concrete integration gaps:

1. **Navigation missing (`Header.tsx`)**: Top-level navigation only lists `NEW ARRIVALS`, `CLOTHING`, `FOOTWEAR`, `ACCESSORIES`, `FORM`, and `RITUALS`. There is no link to `3D TRY-ON` (`/intelligence/tryon`) or `WARDROBE` (`/intelligence/wardrobe`).
2. **Above-the-fold placement on `/account` (`account/page.tsx`)**: `ProfileIntelligenceDashboard` (18.1), `UnifiedCustomerIntelligencePanel` (18.3), and the `Open 3D Virtual Try-On` banner are rendered **at the bottom** of `/account` below Profile Details, Measurements, Commissions, and Order History, making them invisible above the fold on initial load.
3. **Simulated order delivery progression missing in UI (`OrderItemWardrobeAction.tsx`)**: Newly placed simulated orders start at `PROCESSING`, and while `POST /api/v1/orders/{order_number}/fulfilment` exists on the backend, there is no browser control on `/orders/[orderNumber]` to progress a simulated order to `DELIVERED` so the customer can test **Add to Digital Wardrobe**.
4. **3D Try-On colour hex mapping gap (`tryon_service.py`)**: `COLOR_HEX_MAP` lacked `"warm white"` (`#F2EFE9`), causing `Warm White` garments (e.g., `Boxy Poplin Overshirt`) to render as dark grey `#4B4A46` in the 3D WebGL viewer.
5. **Wardrobe source/material filter gap (`WardrobeWalkInCloset.tsx`)**: `/intelligence/wardrobe` did not expose the `AUREN Purchased` vs. `External Clothing` source filter.

---

## 2. Visibility Matrix

| Feature | Component exists | Mounted | Route accessible | Visible | API working | Result / Classification |
|---|---|---|---|---|---|---|
| Profile Intelligence Dashboard (18.1) | Yes (`ProfileIntelligenceDashboard.tsx`) | Yes (`/account`) | Yes (`200`) | Below fold only (authenticated) | Yes (`GET /api/v1/personalisation/preferences`) | **Styling/visibility problem**: buried below fold on `/account`; requires sign-in |
| 3D Virtual Try-On Studio (18.2) | Yes (`VirtualTryOnWorkspace.tsx`, `ThreeTryOnCanvas.tsx`) | Yes (`/intelligence/tryon`) | Yes (`200`) | Yes (WebGL 3D active; colour bug on `Warm White`) | Yes (`POST /api/v1/intelligence/tryon/session`) | **Navigation missing + Runtime/visual bug**: missing from `Header.tsx`; `Warm White` hex missing |
| PDP Try-On & Spec Dossier (18.2 / 18.5) | Yes (`ProductPurchasePanel.tsx`, `ProductIntelligencePanel.tsx`) | Yes (`/products/[slug]`) | Yes (`200`) | Yes | Yes (`GET /api/v1/products/{slug}/intelligence`) | **Pass** |
| Unified Customer Intelligence Panel (18.3) | Yes (`UnifiedCustomerIntelligencePanel.tsx`) | Yes (`/account`) | Yes (`200`) | Below fold only (authenticated) | Yes (`GET /api/v1/intelligence/unified/context`) | **Styling/visibility problem**: buried below fold on `/account` |
| Order-to-Wardrobe Lifecycle (18.4) | Yes (`OrderItemWardrobeAction.tsx`) | Yes (`/orders/[orderNumber]`) | Yes (`200`) | Yes when `DELIVERED` | Yes (`POST /api/v1/orders/{n}/fulfilment`, `POST /api/v1/intelligence/wardrobe/from-order-item`) | **UI control missing**: no browser action to simulate delivery on `SIMULATED_PAID` orders |
| Digital Wardrobe (18.4) | Yes (`WardrobeWalkInCloset.tsx`) | Yes (`/intelligence/wardrobe`) | Yes (`200`) | Yes | Yes (`GET /api/v1/intelligence/wardrobe/items`) | **Navigation missing**: not in `Header.tsx` or `/account` quick-links; missing source filter |

---

## 3. Corrections Applied

1. Added `3D TRY-ON` (`/intelligence/tryon`) and `WARDROBE` (`/intelligence/wardrobe`) links to `Header.tsx` desktop & mobile navigation.
2. Promoted the **AUREN Intelligence Quick Hub** (`Open 3D Virtual Try-On`, `Open Digital Wardrobe`), `ProfileIntelligenceDashboard`, and `UnifiedCustomerIntelligencePanel` on `/account` so they are immediately discoverable.
3. Added `"warm white": "#F2EFE9"` (and `"off white"`, `"cream"`, `"beige"`, `"brown"`, `"khaki"`) to `COLOR_HEX_MAP` in `backend/app/commerce/services/tryon_service.py`.
4. Added a `"Mark Delivered (Demo)"` control on `OrderItemWardrobeAction.tsx` when `fulfilment_status` is `PROCESSING` or `SHIPPED` on simulated orders, so customers can complete the full Order-to-Wardrobe flow directly in the browser.
5. Added `All Sources` / `AUREN Purchased` / `External Clothing` filter to `WardrobeWalkInCloset.tsx`.
