# AUREN Milestone 14.5 — Architecture Audit

## 1. Reusable Infrastructure

- **Intelligence Gateway (`backend/app/commerce/intelligence/gateway.py`)**:
  - `TaskGateway.create_proposal` (`AutonomyLevel.PREPARED_ACTION` / `CONSEQUENTIAL`), `canonical_payload_hash`, TTL expiration (`expires_at`), `AgentActionProposalModel`, `AgentApprovalModel`, `AgentActionAuditLogModel`, and `TaskGateway.run_with_deadline`.
- **Existing Domain Services**:
  - `wishlist_service.create_collection`, `add_item_to_collection` (for saving approved Shopping Lists without touching Cart).
  - `stylist.generate_stylist_recommendations`, `save_stylist_outfit` (for Outfit Planning & Wardrobe Updates).
  - `care.create_care_reminder`, `commerce_intelligence_service.get_post_purchase_insights` (for Care & Replenishment).
  - `commerce_intelligence_service.complete_look_intelligence`, `discover_commerce_products`, `personalisation_service.get_preference_profile`, `visualizer.generate_outfit_visualization` (for Personal Shopping).

## 2. Gaps Identified

1. No persistent multi-step `CommerceWorkflowModel` / `CommerceWorkflowStepModel` state machine (`REQUESTED → PLANNED → AWAITING_APPROVAL → APPROVED → EXECUTING → COMPLETED | PARTIALLY_COMPLETED | FAILED | CANCELLED | REJECTED | EXPIRED`).
2. No step-level retry, idempotent step skip, resumability, or cancellation API (`/api/v1/workflows/*`).
3. No multi-step workflow planning & approval UI inside Unified Assistant and Account.
