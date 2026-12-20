# AUREN Intelligence First Release — Privacy & Security Model

## 1. Core Privacy Guarantees

1. **Customer Ownership at Every Boundary**: All `TaskGateway`, wardrobe, stylist, outfit-studio, fit, and care endpoints require authenticated `Customer` identity (`get_current_customer`) and verify `resource.customer_id == customer.id`.
2. **Private Customer Imagery**:
   - Customer-uploaded garment photos (13.1) and full-body visualisation photos (13.3) are stored outside `frontend/public/` in private server storage and served only through authenticated, ownership-checked API endpoints.
   - Uploads are validated for MIME type, dimensions, and size, with EXIF metadata stripped (reusing the pattern in `review_service.py`).
3. **Separate Explicit Consents**:
   - `MEASUREMENT_STORAGE` (existing in `privacy_service.py`)
   - `WARDROBE_STORAGE` (required before persisting uploaded wardrobe images or AI-extracted attributes)
   - `IMAGE_GENERATION` (separate consent required before personal photo outfit visualisation)
   - Customers can view, export, pause, or permanently delete their uploaded images and preferences.
4. **Encrypted Measurements Never Exposed to LLMs**:
   - `customer_measurement_profiles` remain AES-256-GCM encrypted in `privacy_service.py`.
   - Fit Intelligence calls deterministic `fit_service.py` and `form_service.py`; raw measurements are never included in LLM prompts, `AgentExecutionTrace`, or `AgentActionProposal`.
5. **Bounded Autonomy & Auditability**:
   - Level 2 and Level 3 actions require explicit `AgentApproval` bound to `canonical_payload_hash(payload)`, are invalidated on expiry or payload drift, reject duplicate execution, and record immutable rows in `agent_action_audit_logs`.
   - Untrusted retrieved product text is sanitized (`rag/safety.py`) to prevent prompt injection.
