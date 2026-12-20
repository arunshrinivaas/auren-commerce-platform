# AUREN Intelligence — Architecture Audit (Phase 0)

## 1. Executive Summary

AUREN already has a strong foundation for **AUREN Intelligence**:
- **Google ADK (`google-adk>=2.14.1`)** is installed and used in `backend/app/agents/agent.py` (Recovery Agent — isolated and must remain untouched).
- **Grounded RAG & Concierge** (`backend/app/commerce/rag/`): Hybrid SQLite FTS5 + dense vector retrieval (`retriever.py`, `indexer.py`), deterministic read-only tools (`tools.py`), bounded conversational session memory (`memory.py`, `ConciergeSession`, `ConciergeMessage`, `ConciergePreference`), and prompt-injection sanitization (`safety.py`).
- **Deterministic Commerce Services**: `catalog_service.py`, `cart_service.py`, `order_service.py` (atomic conditional stock reservation), `fit_service.py` (deterministic fit & size guidance), `wishlist_service.py`, `discovery_service.py`, `review_service.py` (with `CUSTOMER` vs `SYNTHETIC_DEMO` provenance isolation), `privacy_service.py` (AES-256-GCM encrypted measurements & immutable consent audit), and `inquiry_service.py`.

## 2. Reusable Services vs. Missing Intelligence Components

| Capability | Existing Asset | Gap / Required for AUREN Intelligence |
|---|---|---|
| Agent Orchestration | `concierge.py` (single-agent read-only) | Central **Google ADK Orchestrator** with intent routing, bounded multi-agent delegation, timeouts, and partial failure handling |
| Typed Contracts | `schemas/concierge.py` | Typed Pydantic contracts: `AgentTask`, `AgentResult`, `AgentContext`, `AgentCapability`, `AgentActionProposal`, `AgentApproval`, `AgentExecutionTrace` |
| Task/Context Gateway | `routers/deps.py` (`get_current_customer`, `require_roles`) | Central **Task/Context Gateway** enforcing customer ownership, session ownership, agent/tool allowlists, request deadlines, and idempotency keys |
| Bounded Autonomy & Approvals | `PendingConciergeAction` (hint only) | Persistent `agent_action_proposals`, `agent_approvals` (bound to canonical payload hash & invalidated on price/variant/qty change), and `agent_action_audit_logs` |
| Observability | `concierge.py` `latency_ms` | Persistent `agent_execution_traces` with tool calls, latency, token usage, provider cost, and failure tracking |
| Style Profile & Wardrobe | `ConciergePreference` (basic) | `customer_style_profiles`, `customer_ai_preferences`, `style_feedback`, `wardrobe_items`, private object storage (Milestone 13.1) |
| Visual Intelligence | None in commerce | Provider-independent `ImageGenerationProvider` & `VisionAnalysisProvider` adapters (Milestone 13.3) |

## 3. Architectural Conflicts & Safeguards

1. **Recovery Agent Isolation**: `backend/app/agents/agent.py` and `recovery.db` must remain completely separate from `backend/app/commerce/intelligence/`.
2. **Measurement & Privacy Boundary**: Raw encrypted measurements (`customer_measurement_profiles`) must NEVER enter LLM prompts; agents must call deterministic `fit_service.py` only.
3. **Catalogue & Review Integrity**: Specialists must resolve every recommendation to an actual `products.id` / `product_variants.id`, never invent prices/stock/delivery dates, and exclude `SYNTHETIC_DEMO` reviews.
4. **No Unrestricted DB/FS Access**: Specialist agents only invoke allowlisted tools registered in `AgentRegistry` via the `TaskGateway`.
