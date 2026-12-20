# AUREN Milestone 14.2 — Unified AUREN Assistant Architecture

## 1. Request Flow

`UnifiedAurenAssistant` (with explicit `page_context`, optional `product_slug`/`product_id`/`order_item_id`, and bounded `history`) → `POST /api/v1/intelligence/assistant/chat` → `detect_unsafe_intent` → Intent & Context Router → `TaskGateway` (`run_with_deadline` + `AgentExecutionTraceModel`) → Existing Specialist Services (`tool_search_products`, `recommend_fit_intelligence`, `generate_stylist_recommendations`, `generate_outfit_visualization`, `ask_care_question`) → Grounded Response Composer (`products`, `pending_action`, `specialists_used`, `trace_id`).

## 2. Context-Aware Routing

| Context | Primary Capabilities |
|---|---|
| `shop` | `discovery_advisor`, `personal_stylist` (with budget & occasion extraction) |
| `pdp` | `fit_intelligence`, `personal_stylist` (`Complete the Look`), `outfit_visualizer`, `post_purchase_care` |
| `wishlist` / `wardrobe` | `personal_stylist` (wardrobe-first), `outfit_visualizer` |
| `visualizer` | `outfit_visualizer` |
| `cart` | `discovery_advisor` (complementary items) |
| `orders` | `post_purchase_care` |
| `account` | `personal_stylist`, `fit_intelligence` |

## 3. Approval & Autonomy Model

- **Read-only (`ADVISORY`)**: Product search, comparison, fit guidance, styling suggestions, and verified care answers execute immediately without extra confirmation.
- **Consequential (`CONFIRM_REQUIRED`)**: Requests to save an outfit or schedule a care reminder return a `pending_action` bound to an `AgentActionProposalModel` (`payload_hash`). Persistence occurs only after the customer explicitly calls `POST /api/v1/intelligence/assistant/confirm`.
- **Prohibited**: Autonomous checkout, order placement, payment initiation, and raw measurement disclosure are strictly blocked.
