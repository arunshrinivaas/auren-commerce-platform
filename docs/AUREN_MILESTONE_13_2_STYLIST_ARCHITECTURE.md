# AUREN Milestone 13.2 — Personal Stylist Agent Architecture

## 1. Specialist Agent & Intelligence Gateway Integration

- **Google ADK Specialist**: `personal_stylist` (`google.adk.agents.Agent`) in `backend/app/commerce/intelligence/stylist.py`, registered in `AgentRegistry` (`registry.py`) with `max_autonomy_level=AutonomyLevel.ADVISORY` and permitted tools `("list_wardrobe_items", "list_wardrobe_outfits", "search_purchasable_products")`.
- **Gateway Enforcement**: Every recommendation call executes through `TaskGateway.build_context`, `authorize_agent`, `authorize_autonomy`, `authorize_tool`, and `run_with_deadline` (`10s`), persisting an `AgentExecutionTraceModel` row.

## 2. Wardrobe-First Outfit Engine & Purchasability

- Retrieves owned garments strictly via `wardrobe_service.list_wardrobe_items`, rotating tops, bottoms, footwear, outerwear, and accessories across **3 distinct outfit combinations** per request.
- Distinguishes `OWNED` (`attribute_confirmed` flag preserved) from `GAP` slots.
- For each gap, `_find_purchasable_products_for_slot` queries `products` where `is_active = 1`, `approval_status = 'APPROVED'`, `stock_quantity > 0`, and `price_paise <= budget_max_paise` (when provided). Never recommends `COMING_SOON` or out-of-stock products as purchasable.

## 3. Persistence & API Contracts (Migration `018_personal_stylist`)

- Tables: `stylist_outfit_recommendations` and `stylist_outfit_records`.
- Endpoints (`backend/app/commerce/routers/stylist.py`):
  - `POST /api/v1/intelligence/stylist/recommend`
  - `GET /api/v1/intelligence/stylist/history`
  - `POST /api/v1/intelligence/stylist/outfits/{outfit_id}/save` (persists to `wardrobe_outfits` via `create_wardrobe_outfit`)
  - `POST /api/v1/intelligence/stylist/outfits/{outfit_id}/alternatives`
- Frontend: `/intelligence/stylist` (`frontend/app/intelligence/stylist/page.tsx` & `PersonalStylistWorkspace.tsx`).
