# AUREN — Milestone 17.0 Agentic AI Experience Audit

## 1. Capability Matrix

| Capability | Implemented | Connected to UI | Uses Google ADK | RAG / Deterministic Logic | TaskGateway & Approval | Fallback Behaviour |
|---|---|---|---|---|---|---|
| **Unified AUREN Assistant** (`assistant.py`) | Yes | Yes (Global drawer + `/shop` + PDP) | `orchestrator.py` defines `AdkAgent`; `assistant.py` uses deterministic regex routing | Regex intent classification + deterministic specialist calls | `TaskGateway` permission checks + Level 2/3 user approval for actions | 100% functional without `GEMINI_API_KEY` |
| **RAG Concierge** (`/concierge`, `concierge.py`) | Yes | Yes (`/concierge`) | No (uses RAG pipeline) | SQLite FTS5 + `local_hash` hybrid retrieval | Read-only (no state mutations) | Deterministic grounded (`AUREN_CONCIERGE_PROVIDER=deterministic_grounded`) |
| **Digital Wardrobe** (`wardrobe_service.py`) | Yes | Yes (`/intelligence/wardrobe`, `/account/wardrobe`) | Via `TaskGateway` contracts | Deterministic ownership + optional `vision.py` tagging | Consent-enforced | `vision.py` deterministic fallback when quota/key absent |
| **Personal Stylist** (`stylist.py`) | Yes | Yes (`/intelligence/stylist`, `/`) | Via `TaskGateway` contracts | Deterministic occasion/wardrobe matching | Save-outfit requires user action | Works offline without LLM |
| **Outfit Visualizer** (`visualizer.py`) | Yes | Yes (`/intelligence/visualizer`, PDP) | Via `TaskGateway` contracts | Composition + optional `image_gen.py` | User-initiated | Editorial composition fallback when image quota unavailable |
| **Fit Intelligence** (`fit_intel.py`) | Yes | Yes (`/intelligence/fit`, PDP Size Guide) | Via `TaskGateway` contracts | Deterministic chest/waist/shoe sizing + AES-256-GCM profiles | Ownership + consent checks | Works offline without LLM |
| **Post-Purchase Care** (`care.py`) | Yes | Yes (`/intelligence/care`, `/account/orders`) | Via `TaskGateway` contracts | Verified `fabric_and_care` parser + deterministic Q&A | Consent-gated care reminders | Safe generic label guidance fallback |
| **Personalisation & Commerce Intel** | Yes | Yes (`/account/preferences`, `/`, `/cart`) | No | Deterministic preference scoring & Complete-the-Look | Opt-in preference reset/consent | Works offline |
| **Autonomous Workflows** (`workflows.py`) | Yes | Yes (`/account` WorkflowHistoryPanel, Assistant) | Via `TaskGateway` | Deterministic multi-step plans (e.g. shopping list) | Explicit customer approval required before execution | Works offline |

## 2. Key Assessment

- **Honest Orchestration Model**: `UnifiedAurenAssistant` does **not** perform autonomous multi-agent LLM handoffs at runtime; it routes intents deterministically via regex + `TaskGateway` to specialist Python services and logs `AgentExecutionTraceModel`. This guarantees predictable, zero-cost local operation.
- **Disconnected/Friction Points**: `/concierge` and `UnifiedAurenAssistant` still maintain separate client histories; `ProductCard` / `/shop` search bar doesn't yet support 1-click `"In Stock Only"` alongside natural-language discovery.
