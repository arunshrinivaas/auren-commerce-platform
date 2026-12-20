# AUREN Milestone 14.2 — Architecture Audit

## 1. Audited Components

- `backend/app/commerce/intelligence/gateway.py`, `contracts.py`, `registry.py`, `orchestrator.py`:
  - Existing `TaskGateway` enforces customer/session context, capability & tool allowlisting, autonomy levels (`ADVISORY`, `PREPARED_ACTION`, `CONFIRM_REQUIRED`), bounded timeouts (`run_with_deadline`), and `AgentExecutionTraceModel` / `AgentActionProposalModel` / `AgentApprovalModel`.
  - Five specialist capabilities are already registered: `personal_stylist`, `outfit_visualizer`, `fit_intelligence`, `post_purchase_care`, and `discovery_advisor`.
- `backend/app/commerce/rag/safety.py`:
  - `detect_unsafe_intent` blocks prompt injection, system-prompt extraction, raw measurement exfiltration, and autonomous checkout requests.
  - `sanitize_untrusted_text` strips control markers (`<|...|>`, `[SYSTEM]`, `[INST]`).
- `frontend/app/layout.tsx`, `frontend/components/commerce/ShoppingConciergeModal.tsx`:
  - `RootLayout` mounts global drawers (`CartDrawer`, `ComparisonTray`), making it the ideal host for a single `UnifiedAurenAssistant` drawer triggered contextually from any storefront or account page.

## 2. Gaps Identified

1. **Multi-Specialist Conversational Orchestrator**: `IntelligenceOrchestrator.execute_task` handles single-turn `search_products` / `get_fit_guidance` only; it does not route across `fit_intelligence`, `personal_stylist`, `outfit_visualizer`, `post_purchase_care`, and `discovery_advisor` with page context and conversation turns.
2. **Unified Assistant Endpoint**: `/api/v1/intelligence/assistant/chat` and `/api/v1/intelligence/assistant/confirm` do not exist yet.
3. **Unified Frontend Drawer**: No single `UnifiedAurenAssistant` drawer exists across PDP, Shop, Wishlist, Cart, Wardrobe, and Orders.
