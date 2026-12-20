# AUREN 18.0 — Customer Intelligence Engine Design

## 1. Unified Consented Profile (Customer-Inspectable Source of Truth)

Reuse `customer_personalisation_profiles` (`181` rows), `customer_measurement_profiles` (`86` rows, AES-256-GCM), and `customer_consents` (`292` rows) rather than duplicating tables; retire `concierge_preferences` (`0` rows). See `docs/milestone-18.0-profile-experience-specification.md` for the full 6-category data & provenance contract.

Supported signals (strictly customer-owned, inspectable in Profile, and consent-scoped):
- **Explicit**: personal units, style aesthetics, preferred/excluded colours, materials, preferred fits/silhouettes, budget range, occasion preferences, optional appearance/complexion palette.
- **Confirmed Body Profile**: AES-256-GCM encrypted body measurements (`CUSTOMER_CONFIRMED` vs `CAMERA_ESTIMATED` requiring explicit confirmation before becoming authoritative; never exposed to LLMs).
- **Ownership & Behavioural**: confirmed Digital Wardrobe ownership (`wardrobe_items`), wishlist saves, recently viewed, styling feedback, delivered purchases (surfaced with source attribution and `Reset`/`Delete` controls).

## 2. Privacy, Governance & Explainability

- **Consent & Boundaries**: Separate `PERSONALISATION`, `MEASUREMENT_STORAGE`, and `BESPOKE_PRODUCTION` consents (`customer_consents`). Revocation immediately stops behavioural learning and clears derived signals.
- **Explainability & Cold-Start**: Every recommendation returns a human-readable reason (e.g., `"Matches your Relaxed fit & Charcoal preference"`). Unconsented/cold-start sessions fall back to editorial popularity & category matching.
- **Reset & Deletion**: Existing `/api/v1/personalisation/reset` clears preference vectors without deleting order history; profile deletion cascades safely.
