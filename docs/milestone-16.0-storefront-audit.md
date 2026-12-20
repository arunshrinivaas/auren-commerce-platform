# AUREN — Milestone 16.0 Storefront & Visual QA Audit

## 1. Visual QA & Storefront Summary

Inspected 22 Playwright captures across 11 routes at Desktop (`1440×900`) and Mobile (`390×844`):
- **HTTP & Layout Health**: All 11 routes returned `200`, `0` horizontal overflow (`scrollWidth === innerWidth`), `0` broken `<img>` tags, and `0` API HTTP `>= 400` errors.
- **Brand & Editorial Alignment**: Warm neutral `#F7F6F3` surface, `#111111` typography, `#EAE8E2` hairline borders, and editorial layout proportions are consistent on Homepage, `/shop`, `/category/shirts`, `/products/boxy-poplin-overshirt`, `/checkout`, and `/concierge`.

## 2. Storefront & Visual Findings

### `SF-01` — Floating `AUREN ASSISTANT` Pill Overlaps Key Content on Mobile & Desktop
- **Relevant Page / Component**: Global floating `AUREN ASSISTANT` launcher button (`UnifiedAssistant` drawer trigger).
- **Actual Observed Behaviour**: On `04_pdp_approved_mobile.png` (`390×844`), the fixed bottom-right `AUREN ASSISTANT` pill covers the product title (`"Boxy Poplin Overshirt"`). On desktop `1440×900`, it overlaps `SAVE TO WISHLIST` on `/products/boxy-poplin-overshirt`, helper text on `/products/brushed-flannel-work-shirt`, and bottom-right card price/text on `/category/shirts`.
- **Root Cause**: Fixed `bottom-right` floating button without compact icon-only mobile mode, scroll-aware tuck, or bottom padding clearance.
- **Business / Customer Impact**: Blocks reading product titles/prices and obscures primary CTA buttons on mobile and laptop viewports.
- **Priority**: **P1**
- **Recommended Implementation**: Collapse to a compact icon-only pill on mobile (`< 768px`) or integrate into the header/PDP action bar, and add bottom safe-area clearance.
- **Dependencies**: None.
- **Estimated Effort**: 0.5 day.

### `SF-02` — Internal `"Proposed Concept"` Planning Copy Exposed to Shoppers
- **Relevant Page / Component**: `/category/shirts`, `/products/brushed-flannel-work-shirt`, and `COMING_SOON` product records (`subtitle`, `description`).
- **Actual Observed Behaviour**: Product cards display `"Proposed Concept · Shirts"` and PDP descriptions display `"(Textured cold-weather overshirt for weekend & casual layering. Proposed concept — not confirmed production inventory.)"`.
- **Root Cause**: Milestone 12 authenticity cleanup removed demo review labels, but `COMING_SOON` product `subtitle` and `description` strings seeded during catalogue planning still contain internal `"Proposed Concept"` phrasing.
- **Business / Customer Impact**: Undermines luxury/editorial brand trust by exposing internal planning terminology to shoppers.
- **Priority**: **P1**
- **Recommended Implementation**: Clean `subtitle` and `description` copy on `COMING_SOON` products in a targeted content-sanitisation migration while preserving `approval_status = 'COMING_SOON'` and `"By Enquiry"` availability state.
- **Dependencies**: Editorial copy review.
- **Estimated Effort**: 0.5–1 day.

### `SF-03` — Slow / Plain-Text Client Loading States on `/cart`, `/account`, `/wishlist`, `/compare`
- **Relevant Page / Component**: `/cart`, `/account`, `/wishlist`, `/compare`.
- **Actual Observed Behaviour**: Screenshots captured after `networkidle` + `500ms` still show centered plain-text placeholders (`LOADING SHOPPING BAG...`, `CHECKING SESSION...`, `LOADING SAVED PIECES...`, `LOADING COMPARISON...`).
- **Root Cause**: Client-side auth/session and guest-token hydration waterfalls before rendering empty or populated states, with no editorial skeleton layout.
- **Business / Customer Impact**: Increases perceived latency and makes key conversion/account pages feel sluggish.
- **Priority**: **P2**
- **Recommended Implementation**: Replace plain-text loading messages with minimal editorial skeleton placeholders matching page layout and parallelise initial client fetches.
- **Dependencies**: None.
- **Estimated Effort**: 1 day.

### `SF-04` — Empty `/checkout` Form Accessible When Shopping Bag Is Empty
- **Relevant Page / Component**: `/checkout`.
- **Actual Observed Behaviour**: Navigating directly to `/checkout` with `BAG SUMMARY (0)` renders the full shipping/contact form with `Total (INR) ₹0`.
- **Root Cause**: Checkout page does not redirect or show an empty-bag guard state when `item_count === 0`.
- **Business / Customer Impact**: Minor UX confusion if a user bookmarks `/checkout` or refreshes after order completion.
- **Priority**: **P3**
- **Recommended Implementation**: Render a clean `"Your shopping bag is empty"` editorial guard with a CTA back to `/shop` when `item_count === 0`.
- **Dependencies**: None.
- **Estimated Effort**: 0.25 day.
