# AUREN Milestone 13.3 — AI Outfit Visualizer Architecture

## 1. Composition & Governed Generation

- **Composition Engine** (`backend/app/commerce/intelligence/visualizer.py`):
  - Resolves `stylist_outfit_id` (Personal Stylist outfits), `product_ids` (authoritative AUREN catalogue), and `wardrobe_item_ids` (Digital Wardrobe items).
  - Builds a structured prompt referencing scene, visual style, and verified item metadata without fabricating attributes or promising physical fit/try-on accuracy.
- **Provider Abstraction** (`backend/app/commerce/intelligence/image_gen.py`):
  - `ImageGenerationProvider` protocol with `GeminiImageGenerationProvider` (bounded `12s` timeout via `asyncio.wait_for`, zero retry on `429 RESOURCE_EXHAUSTED`) and `UnconfiguredImageProvider`.
  - Graceful fallback: on provider timeout, quota exhaustion, or unconfigured key, persists `generation_status = 'FALLBACK_COMPOSITION'`, `is_ai_generated = False`, and displays the resolved actual product & wardrobe images in an editorial outfit board.
- **Intelligence Gateway Integration**: Registered `outfit_visualizer` in `AgentRegistry` (`max_autonomy_level=AutonomyLevel.ADVISORY`) and logged every execution to `agent_execution_traces`.

## 2. Persistence & APIs (Migration `019_outfit_visualizer`)

- Table `outfit_visualizations`: `id`, `customer_id`, `trace_id`, `stylist_outfit_id`, `title`, `scene`, `visual_style`, `product_ids_json`, `wardrobe_item_ids_json`, `resolved_items_json`, `prompt_text`, `provider_name`, `model_name`, `generation_status`, `is_ai_generated`, `storage_path`, `mime_type`, `idempotency_key` (unique), `is_saved`, `is_deleted`, `error_message`, `created_at`, `updated_at`.
- Endpoints (`backend/app/commerce/routers/visualizer.py`):
  - `POST /api/v1/intelligence/visualizer/compose`
  - `POST /api/v1/intelligence/visualizer/generate`
  - `GET /api/v1/intelligence/visualizer/history`
  - `GET /api/v1/intelligence/visualizer/{visualization_id}`
  - `GET /api/v1/intelligence/visualizer/{visualization_id}/image`
  - `POST /api/v1/intelligence/visualizer/{visualization_id}/save`
  - `DELETE /api/v1/intelligence/visualizer/{visualization_id}`
- Frontend: `/intelligence/visualizer` (`frontend/app/intelligence/visualizer/page.tsx` & `OutfitVisualizerWorkspace.tsx`).
