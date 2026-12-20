# AUREN Intelligence First Release — System Architecture

## 1. Unified Platform Architecture

All four First Release capabilities operate through one **Google ADK Orchestrator** (`auren_intelligence_orchestrator`) and **TaskGateway** (`backend/app/commerce/intelligence/`):

```text
Frontend (/intelligence/*)
   │  Typed JSON over Next.js BFF (/api/commerce/*)
   ▼
FastAPI Router (/api/v1/intelligence/*)
   │
   ▼
TaskGateway (Auth · Session Ownership · Tool Allowlists · Deadlines · Idempotency · Approvals)
   │
   ▼
Google ADK Orchestrator (Intent Classification · Bounded Delegation · Trace Logging)
   ├──▶ Digital Wardrobe + Personal Stylist (13.1 / 13.2) ──▶ catalog_service + rag/tools
   ├──▶ AI Outfit Visualizer (13.3) ─────────────────────────▶ ImageGenerationProvider + VisionAnalysisProvider
   ├──▶ Fit Intelligence (13.4) ─────────────────────────────▶ fit_service + form_service + privacy_service
   └──▶ Post-Purchase Care (13.5) ───────────────────────────▶ order_service + products.fabric_and_care + care_reminders
```

## 2. Bounded Autonomy Contract

- **Level 1 (`ADVISORY`)**: Wardrobe analysis, outfit recommendations, visual concept generation, deterministic sizing guidance, verified care explanation. Executes immediately within `TaskGateway` deadline.
- **Level 2 (`PREPARED_ACTION`)**: Save outfit, add wardrobe item, prepare cart, create care reminder, prepare product enquiry. Emits `AgentActionProposal` (`PENDING`, SHA-256 `payload_hash`, TTL expiry); requires explicit `AgentApproval` before state mutation.
- **Level 3 (`CONSEQUENTIAL`)**: Checkout/purchase, payment, cancellation, return, refund, sensitive data modification. Requires explicit customer confirmation, live payload-hash verification (invalidating on price/variant/quantity drift), and authoritative backend validation.

## 3. Non-Duplication & Safety Boundaries

- **No LLM Sizing**: Fit Intelligence delegates exclusively to deterministic `fit_service.py` and `form_service.py`; raw measurements never enter LLM prompts.
- **No Fabricated Care**: Post-Purchase Care derives instructions strictly from `products.fabric_and_care` and verified specification tables.
- **No Real-Time AR Overclaiming**: Level 1 & Level 2 Outfit Studio use static composition/generation; real-time AR/VTO is evaluated separately as a feasibility assessment.
