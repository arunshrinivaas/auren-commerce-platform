# AUREN 18.0 — Current-State Inventory

## 1. Platform Summary

- **Backend**: FastAPI + SQLAlchemy async (`26` router modules under `backend/app/commerce/routers/`).
- **Frontend**: Next.js `16.5.2` App Router + React + TypeScript + Tailwind CSS 4 (`31` `page.tsx` routes).
- **Database**: SQLite (`auren_commerce.db`, `84` tables, latest migration `022_autonomous_workflows`).
- **3D / CV Tooling**: `arm64` Apple Silicon host; `blender` not installed; `three`, `@react-three/fiber`, and `@mediapipe/tasks-vision` not yet installed.

## 2. Component Classification

| Component | Classification | Evidence & Notes |
|---|---|---|
| Catalogue (`100` products, `536` variants, `73` `product_images`) | **Implemented & Operational** | `10` `APPROVED` RTW (`22/22` colourways photographed), `90` `COMING_SOON` (`43` `product_enquiries`), `Ready to Ship` filter live |
| Cart, Checkout & Order Privacy | **Implemented & Operational** | Transactional stock reservation, `SIMULATED_PAID`, `X-Order-Receipt-Token` + `HttpOnly` `auren_order_receipt` cookie |
| Reviews & Q&A (`1,000` `product_reviews`) | **Implemented & Operational** | Purchase-eligibility enforced (`403`/`409`), `SYNTHETIC_DEMO` hidden (`enable_demo_reviews=False`), `0` genuine reviews yet |
| Personalisation Engine (`customer_personalisation_profiles`: `181`) | **Deterministic Engine** | Stores consented category/colour/fit/occasion/budget preferences; lacks delivered-order wardrobe feedback loop |
| Digital Wardrobe (`wardrobe_items`: `261`, `wardrobe_outfits`: `131`) | **Implemented & Operational** | Private uploads, consent checks, deterministic `vision.py` fallback; not yet auto-linked to `DELIVERED` orders |
| Personal Stylist (`stylist_outfit_records`: `924`) | **Deterministic Engine** | Combines wardrobe + purchasable items; registered in `AgentRegistry` (`personal_stylist`) |
| Fit Intelligence (`customer_measurement_profiles`: `86`) | **Deterministic Engine** | AES-256-GCM encrypted measurements + deterministic sizing; `product_fit_guides` table is empty (`0`) |
| Outfit Visualizer (`outfit_visualizations`: `120`) | **Partially Implemented** | 2D composition + optional `image_gen.py`; **no 3D avatar or 3D garment visualisation** |
| RAG Concierge (`/concierge`) | **Deterministic / Hybrid RAG** | SQLite FTS5 + `local_hash`; shared `sessionStorage` history with `UnifiedAurenAssistant` |
| Unified Assistant (`assistant.py`, `orchestrator.py`) | **Deterministic Routing + TaskGateway** | `AdkAgent` defined in `orchestrator.py`, runtime uses regex routing + `TaskGateway` + `AgentExecutionTraceModel` (`1,000` traces) |
| Autonomous Workflows (`commerce_workflows`: `87`) | **Deterministic Engine** | Confirmation-gated multi-step plans (e.g. shopping list) |
| Post-Purchase Care (`care_history`: `281`, `care_reminders`: `23`) | **Deterministic Engine** | Verified `fabric_and_care` Q&A + consented reminders + `"Leave a Review"` CTA |
| Order → Wardrobe Ownership Confirmation | **Missing** | No workflow converting `DELIVERED` order items into confirmed Digital Wardrobe assets |
| 3D Virtual Try-On (Body Avatar + Garment) | **Missing** | Target 3D-First capability for Milestone 18 |

## 3. Redundancies & Unused Tables

- `concierge_preferences` (`0` rows) duplicates preference storage handled by `customer_personalisation_profiles` (`181` rows).
- `product_apparel_specs`, `product_object_specs`, `product_ritual_specs`, `product_fit_guides` have `0` rows (editorial specs currently live on `products` columns).
