# AUREN 18.0 — Revised Implementation Roadmap

## 18.1 — Customer Profile and Intelligence Foundation
- **Objectives**: Transform `/account` into the customer-facing Personal Intelligence Dashboard covering all 6 categories (Personal, Body, Style, Appearance, Shopping, Lifestyle) with attribute provenance, validation status, confidence, explainability, and category-level consent (`View`/`Edit`/`Correct`/`Reset`/`Delete`).
- **Reuse**: `Customer`, `CustomerPersonalisationProfile` (`181` rows), `CustomerMeasurementProfile` (`86` AES-256-GCM rows), `CustomerConsent` (`292` rows).
- **DB Changes**: Minimal additive columns on `customer_personalisation_profiles` (`excluded_colors_json`, `preferred_materials_json`, `appearance_preferences_json`, `preferred_units`, `preferred_sizes_json`, `attribute_provenance_json`) + `CAMERA_PROPORTION_CAPTURE` consent type.
- **Acceptance Criteria**: Every recommendation/fit attribute is visible and editable in Profile; camera-estimated measurements cannot overwrite confirmed measurements without explicit confirmation; AES-256-GCM and ownership isolation preserved.
- **Complexity**: Medium (2–3 days).

## 18.2 — 3D Virtual Try-On
- **Objectives**: Browser-rendered Three.js / React Three Fiber rotatable 3D parametric body avatar consuming validated Body Profile measurements, category-aware 3D garment shells, live colourway/size switching, deterministic ease fit-zone cues, and optional client-side MediaPipe proportion estimation.
- **Reuse**: `CustomerMeasurementProfile`, `fit_intel.py`, `ProductDetail`.
- **Complexity**: High (3–4 days).

## 18.3 — Specialist Agent Integration
- **Objectives**: Wire all specialist engines (Personal Stylist, Occasion Intelligence, Fit Intelligence, Commerce Intelligence, Product Care) to consume the unified Customer Profile via scoped `TaskGateway` context without duplicating profile stores.
- **Complexity**: Medium (2 days).

## 18.4 — Digital Wardrobe and Orders
- **Objectives**: Closed-loop `DELIVERED` order → `"Confirm & Add to Wardrobe"` ownership confirmation reusing `Order`, `OrderItem`, and `WardrobeItem`; prevent undelivered/cancelled items from being marked owned.
- **Complexity**: Medium (2 days).

## 18.5 — Product Intelligence and Aftercare
- **Objectives**: Enrich editorial specs (`product_apparel_specs`, `product_ritual_specs`, `product_object_specs`, `product_fit_guides`) for all `100` products and strengthen post-delivery care & review loops.
- **Complexity**: Medium (2 days).

## 18.6 — Manager Presentation Experience
- **Objectives**: Complete brand-led presentation validation across all `100` products, Profile Intelligence Dashboard, 3D Virtual Try-On, Order → Wardrobe lifecycle, and truthful availability/payment disclosures on desktop (`1440×900`) and mobile (`390×844`).
- **Complexity**: Low–Medium (1–2 days).
