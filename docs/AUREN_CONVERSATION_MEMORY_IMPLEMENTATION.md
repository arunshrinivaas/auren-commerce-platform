# AUREN — Milestone 7.2: Conversational Context & Memory Implementation

## 1. Database & Migration (`013_concierge_memory`)
- **Migration** (`backend/app/commerce/migrations/runner.py`) & **ORM Models** (`backend/app/commerce/models/concierge.py`):
  - `concierge_sessions`: Stores `id`, `customer_id XOR guest_token`, `session_memory_json`, `is_active`, `expires_at` (24-hour TTL), `created_at`, `updated_at`.
  - `concierge_messages`: Stores `session_id`, `role`, `content`, `referenced_slugs_json`, `tools_used_json`, `created_at`.
  - `concierge_preferences`: Authenticated customer preference store (`consent_granted`, `preferred_department`, `preferred_style`, `preferred_occasion`, `color_preferences_json`, `budget_max_paise`).

## 2. Bounded Memory, Reference Resolution & Action Confirmation
- **Memory Service** (`backend/app/commerce/rag/memory.py`):
  - **Bounded Context Window**: Passes only the last `MAX_HISTORY_TURNS = 6` turns to the orchestrator.
  - **Structured Session Memory**: Extracts `preferred_department`, `requested_occasion`, `preferred_style`, `color_preferences`, `budget_max_paise`, `recommended_slugs`, and `comparison_slugs` using validated Pydantic schemas (`SessionMemory`).
  - **Reference Resolution (`resolve_contextual_references`)**: Resolves ordinals (`"the second option"`, `"Compare the first two"`), pronouns (`"that shirt"`, `"that one"`, `"Show me something similar"`), and wishlist intents (`"Add that to my wishlist"`).
  - **Human-in-the-Loop Confirmation**: Returns `PendingConciergeAction` (`ADD_TO_WISHLIST`) for explicit user confirmation rather than mutating state autonomously; ambiguous requests ask for clarification.
- **API & BFF**:
  - `POST /api/v1/concierge/chat`, `GET /api/v1/concierge/session`, `POST /api/v1/concierge/session/reset`
  - `GET / PUT / DELETE /api/v1/concierge/preferences` (authenticated only)
  - `frontend/app/api/commerce/[...path]/route.ts` forwards `auren_concierge_session` `HttpOnly` cookie ↔ `X-Concierge-Session` header.
- **Frontend UI** (`frontend/components/concierge/ConciergeClient.tsx`): Persists `session_id` across turns, renders `New Conversation` reset control, and renders `Confirm` action card for pending wishlist additions.
