# AUREN — Agentic AI & Shopping Intelligence Design

## 1. Architectural Decision: Single Orchestrator + Specialised Tools vs. Independent Agents
- **Recommendation**: **Single Customer Concierge Orchestrator with Specialised Deterministic Tools** (over 6 independent autonomous agents).
- **Rationale**:
  - **Lower Latency**: Avoids multi-agent handoff hops (`TTFT < 700ms` vs. `2–4s` with agent-to-agent routing).
  - **Strict Guardrails**: One central policy/output validator enforces `APPROVED` vs. `COMING_SOON` provenance, SQL-authoritative pricing, and zero measurement PII exposure.
  - **Simpler Observability**: Single trace ID per user turn across tool calls.
- **Isolation**: Existing **Recovery Agent** (`backend/app/agents/agent.py` + `recovery.db`) remains **100% isolated** for internal ops incident investigation only.

---

## 2. Shopping Intelligence Capabilities & Tool Contracts

| Tool / Capability | Inputs | Authoritative Backend Source | Guardrails & Permissions |
| :--- | :--- | :--- | :--- |
| `search_catalog` | `query`, `department`, `category`, `max_price_paise`, `size`, `color`, `in_stock_only` | SQL (`catalog_service.list_products`) | Read-only; excludes `DRAFT`; clearly flags `COMING_SOON` items as non-purchasable |
| `get_product_details` | `slug` | SQL (`catalog_service.get_product_by_slug`) | Returns live price, variants, stock, and `provenance_label` |
| `retrieve_knowledge` | `query`, `department`, `slug` | Hybrid `pgvector` + `tsvector` RAG | Read-only; returns cited chunks only; no customer PII |
| `recommend_complements` | `anchor_slug`, `budget_paise` | SQL + rule-based outfit/regimen graph | Only recommends `APPROVED` in-stock items for purchase, or labels `COMING_SOON` concepts |
| `get_order_status` | `order_number` *(authenticated)* | SQL (`order_service`) | Enforces `customer_id == current_user.id`; read-only |
| `draft_cart_action` | `variant_id`, `quantity` | **Human-in-the-loop UI confirmation** | Agent **proposes** action; frontend renders explicit **"Add to Bag"** confirmation button; never auto-checks out |

### Excluded / Separate Roles
- **Operations & Analytics Agents**: Do **not** expose to customers; serve internal `ADMIN` dashboards only via read-only BI views (no write/refund/price-override autonomy without human approval).

---

## 3. Reliability, Security & Observability Controls
- **Prompt Injection Protection**: Separate system instructions from untrusted user input and retrieved text; strict JSON-schema tool arguments validated by Pydantic; output filter strips any accidental internal IDs or stack traces.
- **Timeouts & Retries**: Tool timeout `2.5s` (SQL) / `4.0s` (RAG); max `1` retry on transient read timeout; graceful fallback to SQL keyword search if LLM/vector tier degrades.
- **Rate Limiting**: Per-IP & per-user token bucket (e.g. `20 req/min` on `/api/v1/concierge/chat`) to bound LLM cost.
- **Observability**: Structured trace logs (`trace_id`, `tool_name`, `latency_ms`, `retrieved_doc_ids`, `token_count`) — **never logging customer measurement payloads**.
- **Acceptance Criteria**: `100%` of price/stock answers match live SQL; `0` unauthorized cart/checkout mutations; `0` cross-customer order leaks; `95%` of concierge turns complete `< 2.0s`.
