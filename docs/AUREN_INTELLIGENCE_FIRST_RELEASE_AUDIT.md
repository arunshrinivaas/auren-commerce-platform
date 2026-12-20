# AUREN Intelligence First Release — Codebase Audit (Phase 0)

## 1. Inspected Modules & Database State

- **Agent Orchestration**: `backend/app/agents/agent.py` (Recovery Agent — isolated), `backend/app/commerce/intelligence/` (`orchestrator.py`, `gateway.py`, `registry.py`, `contracts.py`), `backend/app/commerce/routers/intelligence.py`.
- **RAG & Conversational Memory**: `backend/app/commerce/rag/concierge.py`, `memory.py`, `retriever.py`, `indexer.py`, `tools.py`, `safety.py`, `backend/app/commerce/models/concierge.py`, `backend/app/commerce/models/rag.py`.
- **Fit, Custom Fit & Privacy**: `backend/app/commerce/services/fit_service.py`, `form_service.py`, `privacy_service.py`, `backend/app/commerce/models/privacy.py`, `fit.py`, `form.py`.
- **Catalogue, Orders & Reviews**: `backend/app/commerce/services/catalog_service.py`, `order_service.py`, `review_service.py`, `wishlist_service.py`, `discovery_service.py`, `backend/app/commerce/migrations/runner.py`.
- **Database Snapshot (`backend/auren_commerce.db`)**:
  - `100` active products (`100 / 100` have `fabric_and_care` populated), `536` variants.
  - `10` `customer_measurement_profiles` encrypted with AES-256-GCM.
  - `16` applied schema migrations (`001` through `016_intelligence_core`).
  - `1,000` isolated `SYNTHETIC_DEMO` reviews (`review_origin = 'SYNTHETIC_DEMO'`, excluded from public APIs and RAG).

## 2. Reusable Services (Do Not Duplicate)

1. **Product Discovery & Availability**: `rag/tools.py` (`tool_search_products`, `tool_get_product_details`, `tool_compare_products`, `tool_get_product_availability`) and `catalog_service.py`.
2. **Deterministic Fit & Custom Fit**: `fit_service.py` (`_get_review_fit_consensus` + deterministic size guidance) and `form_service.py` (`evaluate_configuration`, `preview_form_configuration`, `create_form_configuration`).
3. **Encrypted Measurements & Consents**: `privacy_service.py` (`update_consent`, `list_consents`, `list_consent_audit_logs`, AES-256-GCM measurement CRUD).
4. **Orders, Wishlist & Cart**: `order_service.py` (atomic conditional stock reservation), `cart_service.py`, `wishlist_service.py`, `discovery_service.py`.
5. **Intelligence Core (M13.0)**: `TaskGateway`, `AgentRegistry`, `IntelligenceOrchestrator` (`google.adk.agents.Agent`), `agent_execution_traces`, `agent_action_proposals`, `agent_approvals`, `agent_action_audit_logs`.

## 3. Missing Components & Migration Dependencies

| Capability | Missing Components | Target Milestone |
|---|---|---|
| **Digital Wardrobe** | `wardrobe_items`, `wardrobe_item_images`, `wardrobe_item_attributes`, `wardrobe_outfits`, `wardrobe_outfit_items`, private image storage + upload validation + vision attribute confirmation | **13.1** |
| **Personal Stylist** | `customer_style_profiles`, `customer_ai_preferences`, `style_feedback`, Stylist ADK specialist + outfit composition engine | **13.2** |
| **AI Outfit Visualizer** | `ImageGenerationProvider` & `VisionAnalysisProvider` adapters, `image_generation_jobs` cost/timeout tracking, private generated-asset storage, AR/VTO feasibility assessment | **13.3** |
| **Fit Intelligence** | Unified RTW + Custom Fit advisory specialist connecting `fit_service` + `form_service` + `privacy_service` without exposing raw measurements to LLMs | **13.4** |
| **Post-Purchase Care** | Confirmed-delivery trigger (`delivered_at` / delivery status), `care_profiles`, `care_reminders`, `notification_preferences` (quiet hours, pause/cancel) | **13.5** |

## 4. Provider & External Dependencies

- **Multimodal Vision & Image Generation**: Requires `GEMINI_API_KEY` (or configured provider adapter credentials) with quota availability (`HTTP 429 RESOURCE_EXHAUSTED` observed on image generation as of `2026-12-17`).
- **Notification Channels**: Email/push/SMS transport adapters are not yet configured for `13.5` care reminders; in-app reminder state and preference persistence will be implemented first.
