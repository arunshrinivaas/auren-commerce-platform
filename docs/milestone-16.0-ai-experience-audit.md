# AUREN — Milestone 16.0 AI Shopping Experience Audit

## 1. Current AI Capability & Fallback Baseline

- **Capabilities Audited**: Unified AUREN Assistant (floating drawer), `/concierge` (SQLite FTS5 RAG Concierge), Digital Wardrobe (`/intelligence/wardrobe`), Personal Stylist (`/intelligence/stylist`), Outfit Visualizer (`/intelligence/visualizer`), Fit Intelligence (`/intelligence/fit`), Post-Purchase Care (`/intelligence/care`), Personalisation Engine (`/account/preferences`), Commerce Intelligence (`CompleteTheLook` on `/cart`, `StylistRecommendationSection` on `/`), and Autonomous Workflows.
- **Fallback Integrity**: Verified in Milestone 15.3 that all core shopping and deterministic AI/RAG flows run cleanly with `GEMINI_API_KEY=""` and `AUREN_CONCIERGE_PROVIDER="deterministic_grounded"`.

## 2. AI Experience Integration Findings

### `AI-01` — Dual Conversational Entry Points (`/concierge` vs Floating `AUREN ASSISTANT`)
- **Relevant Page / Component**: `/concierge` (`11_concierge_desktop.png`) vs global floating `AUREN ASSISTANT` drawer.
- **Actual Observed Behaviour**: Customers have two distinct conversational interfaces: `/concierge` (positioned as `"READ-ONLY GROUNDED ADVISORY — AUREN Concierge"`) and the bottom-right `AUREN ASSISTANT` drawer (Unified Assistant). `/concierge` is in the mobile nav menu (`Header.tsx:186`) while desktop header shows neither `/concierge` nor `Assistant`.
- **Root Cause**: Milestone 6 built `/concierge` and Milestone 14.2 added the Unified Assistant drawer without consolidating or cross-linking them.
- **Business / Customer Impact**: Confuses shoppers about which assistant can perform actions (wardrobe, fit, cart workflows) vs read-only Q&A.
- **Priority**: **P1**
- **Recommended Implementation**: Route `/concierge` queries through the Unified Assistant or clearly position `/concierge` as the full-screen view of the Unified AUREN Assistant, and expose one consistent entry point in the desktop header/utility bar.
- **Dependencies**: Preserve existing `/concierge` Playwright coverage.
- **Estimated Effort**: 1–1.5 days.

### `AI-02` — Mobile & PDP Overlap From Persistent `AUREN ASSISTANT` Launcher
- **Relevant Page / Component**: Floating `AUREN ASSISTANT` trigger (`04_pdp_approved_mobile.png`).
- **Actual Observed Behaviour**: Fixed bottom-right launcher overlaps PDP titles on mobile and `SAVE TO WISHLIST` on desktop, even though PDPs already have an inline `"ASK AUREN ASSISTANT ABOUT FIT, STYLING OR CARE"` button.
- **Root Cause**: Global floating button renders unconditionally with full text label at all breakpoints, duplicating the PDP inline button.
- **Business / Customer Impact**: Visual clutter and obscured product info on mobile.
- **Priority**: **P1**
- **Recommended Implementation**: Hide or minimise the floating launcher on `/products/[slug]` (where the inline contextual button already exists) and use a compact icon-only trigger on mobile viewports.
- **Dependencies**: `SF-01`.
- **Estimated Effort**: 0.5 day.

### `AI-03` — Intelligence Capabilities Discoverability Outside `/account` & Footer
- **Relevant Page / Component**: `Header.tsx`, `Footer.tsx`, `/intelligence/*`.
- **Actual Observed Behaviour**: Stylist, Visualizer, Wardrobe, Fit, and Care live under `/intelligence/*` and footer/account links; shoppers browsing `/shop` or `/category/[slug]` have no lightweight natural-language `"Find by occasion / fabric"` prompt.
- **Root Cause**: Intelligence pages were built as dedicated workspaces first and partially embedded on `/`, `/products/[slug]`, and `/cart`.
- **Business / Customer Impact**: Reduces organic adoption of AUREN's AI differentiation during product discovery.
- **Priority**: **P2**
- **Recommended Implementation**: Add subtle contextual prompts in `/shop` search bar (`"Search or ask AUREN (e.g. breathable summer shirt)..."`) that can hand off to the Unified Assistant.
- **Dependencies**: `AI-01`.
- **Estimated Effort**: 0.5–1 day.
