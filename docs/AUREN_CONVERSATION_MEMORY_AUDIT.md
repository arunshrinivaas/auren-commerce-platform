# AUREN — Milestone 7.2: Conversational Context & Privacy-Safe Memory Audit

## 1. Current Concierge & Privacy Baseline
- **Concierge Orchestrator (`backend/app/commerce/rag/concierge.py`)**: Currently stateless per request (`POST /api/v1/concierge/chat`), with no `session_id`, no recent message history, no pronoun/ordinal reference resolution (`"that shirt"`, `"the second option"`, `"the first two"`), and no session memory.
- **Safety & Privacy (`backend/app/commerce/rag/safety.py`, `privacy_service.py`)**:
  - `detect_unsafe_intent()` blocks prompt injection, measurement extraction, credentials, and autonomous checkout.
  - Customer measurements are AES-256-GCM encrypted (`customer_measurement_profiles`) and strictly excluded from RAG/LLM contexts.
- **Frontend (`frontend/components/concierge/ConciergeClient.tsx`)**: Holds turns in React state only; does not persist session ID across reloads, cannot reset backend context, and has no consented preference controls or human-in-the-loop wishlist confirmation cards.

## 2. Architecture for Privacy-Safe Conversational Memory
1. **Bounded Conversation Sessions (`concierge_sessions`, `concierge_messages`)**:
   - Opaque `session_id` (UUID) bound to either `customer_id` (authenticated) or `guest_token` (`X-Concierge-Session` / `auren_concierge_session` `HttpOnly` cookie), preventing cross-session access.
   - Sliding window of recent turns (`MAX_CONTEXT_TURNS = 6` messages sent to orchestrator, never unbounded history) + automatic TTL expiration (`expires_at`, default 24 hours).
   - Temporary structured `session_memory_json`: `preferred_department`, `requested_occasion`, `preferred_style`, `color_preferences`, `budget_max_paise`, `recommended_slugs`, `comparison_slugs`.
2. **Explicitly Consented Persistent Preferences (`concierge_preferences`)**:
   - Disabled by default (`consent_granted = False`).
   - Only persisted for authenticated customers who explicitly opt in; guests never get permanent preference profiles.
   - Customers can view, edit, disable, or delete their preferences at any time (`GET/PUT/DELETE /api/v1/concierge/preferences`).
3. **Human-in-the-Loop Action Confirmation**:
   - Requests like `"Add that to my wishlist"` resolve the intended product from conversation state and return a `pending_action` confirmation object (`action_type: "ADD_TO_WISHLIST"`, `product_id`, `product_slug`, `product_name`) without mutating state until the customer explicitly confirms. Ambiguous references ask for clarification instead of guessing.
