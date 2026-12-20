# AUREN 18.0 — Target AI-Native Personalized Commerce Architecture

## 1. Architectural Principles

- **Brand-Led Storefront**: Homepage remains editorial and brand-led; AI is embedded contextually on PDPs (Fit, 3D Try-On, Styling, Care), `/account` (Customer Intelligence & Orders → Wardrobe), and `/intelligence/*`.
- **Google ADK + TaskGateway Continuity**: Preserve `AgentRegistry`, `TaskGateway`, `AgentExecutionTraceModel`, and deterministic offline fallbacks; do not introduce another orchestration framework.
- **Local-First Free Stack**: FastAPI, Next.js `16.5.2`, SQLite (`auren_commerce.db`), local filesystem private media, and browser-native WebGL (`Three.js` / `@react-three/fiber`) + `MediaPipe` for 3D Try-On Phase 1.

## 2. Target System Layers

1. **Customer Profile as Source of Truth (`/account` Intelligence Dashboard)**: Exposes all 6 profile categories (Personal, Body, Style, Appearance, Shopping, Lifestyle) with per-attribute provenance (`CUSTOMER_CONFIRMED`, `CAMERA_ESTIMATED`, `BEHAVIOUR_DERIVED`, `ALGORITHMIC_INFERENCE`), confidence, validation status, explainability, and category-level consent (`View`/`Edit`/`Correct`/`Reset`/`Delete`) backed by `customer_personalisation_profiles` (`181` rows) and AES-256-GCM `customer_measurement_profiles` (`86` rows).
2. **Editorial Catalogue Layer (`100` Products)**: Presentation Mode for all `100` curated products with AUREN-authored editorial specs, truthful `APPROVED` (`10`) vs `COMING_SOON` (`90`) states, and strict isolation of `SYNTHETIC_DEMO` reviews.
3. **3D-First Virtual Try-On Layer**: Browser-rendered parametric 3D human body avatar (`Three.js` / `@react-three/fiber`) consuming the validated Body Profile, paired with category-aware 3D garment shells and colourway/size switching. Visualisation state remains separate from confirmed measurements.
4. **Closed-Loop Ownership Lifecycle**: `Order Placed → Simulated Payment → Fulfilment → Delivered → Customer Ownership Confirmation → Digital Wardrobe → Personal Stylist → Product Care`.
