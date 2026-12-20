# AUREN Intelligence — Implementation Plan

## Milestone Sequence

| Milestone | Scope | Key Deliverables |
|---|---|---|
| **13.0 (Current)** | **Intelligence Core & Task Gateway** | Typed Pydantic contracts (`AgentTask`, `AgentResult`, `AgentContext`, `AgentCapability`, `AgentActionProposal`, `AgentApproval`, `AgentExecutionTrace`), `AgentRegistry`, `TaskGateway`, Google ADK Orchestrator scaffold, Bounded Autonomy (Levels 1/2/3), Migration `016`, `/api/v1/intelligence/*` endpoints, unit & security tests |
| **13.1** | Customer Style Profile & Digital Wardrobe | `customer_style_profiles`, `customer_ai_preferences`, `style_feedback`, `wardrobe_items` + private image upload/consent/retention, `/intelligence/wardrobe` |
| **13.2** | Personal Stylist & Outfit Composition | Stylist agent using real catalogue + wardrobe + budget/occasion constraints |
| **13.3** | Visual Intelligence & Outfit Studio | `ImageGenerationProvider` & `VisionAnalysisProvider` adapters, private lookbook generation, `/intelligence/outfit-studio` |
| **13.4** | Smart Shopping Agent & Bounded Autonomy | Cart/wishlist preparation, comparison, availability verification, approval-gated mutations |
| **13.5** | Occasion Planner & Grooming Concierge | Travel/event packing lists, verified grooming routines, `/intelligence/occasions`, `/intelligence/grooming` |
| **13.6** | Post-Purchase Companion & Lifecycle | Order status, care guidance, return eligibility, approved reminders |

## Phase 1 (Milestone 13.0) Technical Design

1. **Migration `016_intelligence_core`**:
   - `agent_execution_traces`: `id`, `task_id`, `customer_id`, `session_id`, `agent_name`, `intent`, `autonomy_level`, `status`, `latency_ms`, `prompt_tokens`, `completion_tokens`, `tool_calls_json`, `error_message`, `created_at`
   - `agent_action_proposals`: `id`, `trace_id`, `customer_id`, `action_type`, `autonomy_level`, `payload_json`, `payload_hash`, `idempotency_key`, `status` (`PENDING` | `APPROVED` | `EXECUTED` | `INVALIDATED` | `REJECTED` | `EXPIRED`), `expires_at`, `created_at`, `updated_at`
   - `agent_approvals`: `id`, `proposal_id`, `customer_id`, `decision` (`APPROVED` | `REJECTED`), `bound_payload_hash`, `notes`, `created_at`
   - `agent_action_audit_logs`: `id`, `proposal_id`, `customer_id`, `actor_id`, `action`, `previous_status`, `new_status`, `details_json`, `created_at`
2. **Bounded Autonomy Enforcement**:
   - **Level 1 (`ADVISORY`)**: Read-only discovery, styling advice, comparisons. Executes immediately within `TaskGateway` deadline.
   - **Level 2 (`PREPARED_ACTION`)**: Cart/wishlist/enquiry/wardrobe proposals. Creates `AgentActionProposal` (`PENDING`) with SHA-256 `payload_hash` and expiry; requires explicit customer `AgentApproval` matching `bound_payload_hash` before execution.
   - **Level 3 (`CONSEQUENTIAL`)**: Purchase, payment, cancellation, refund, sensitive profile changes. Requires explicit customer confirmation, live payload hash verification (invalidating on price/variant/quantity drift), and authoritative backend validation.
3. **Google ADK Orchestrator**:
   - Uses `google.adk.agents.Agent` to represent the root `auren_intelligence_orchestrator` with deterministic intent classification, bounded timeout (`asyncio.wait_for`), specialist capability routing via `AgentRegistry`, and partial-failure fallback.
