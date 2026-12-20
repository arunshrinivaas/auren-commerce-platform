# AUREN Intelligence First Release — Data Model

## 1. Existing Foundation (Milestone 13.0 — Migration `016_intelligence_core`)

- `agent_execution_traces`: `id`, `task_id`, `customer_id`, `session_id`, `agent_name`, `intent`, `autonomy_level`, `status`, `latency_ms`, `prompt_tokens`, `completion_tokens`, `tool_calls_json`, `error_message`, `created_at`.
- `agent_action_proposals`: `id`, `trace_id`, `customer_id`, `action_type`, `autonomy_level`, `payload_json`, `payload_hash`, `idempotency_key` (unique), `status`, `expires_at`, `created_at`, `updated_at`.
- `agent_approvals`: `id`, `proposal_id`, `customer_id`, `decision`, `bound_payload_hash`, `notes`, `created_at`.
- `agent_action_audit_logs`: `id`, `proposal_id`, `customer_id`, `actor_id`, `action`, `previous_status`, `new_status`, `details_json`, `created_at`.

## 2. Planned Domain Models (Milestones 13.1 – 13.5)

### Digital Wardrobe & Style Profile (13.1 / 13.2)
- `customer_style_profiles` (`customer_id` PK/FK, `preferred_style`, `preferred_fit`, `budget_tier`, `occasion_preferences_json`, `color_preferences_json`, `updated_at`)
- `customer_ai_preferences` (`customer_id` PK/FK, `stylist_enabled`, `wardrobe_vision_consent`, `image_generation_consent`, `updated_at`)
- `style_feedback` (`id`, `customer_id`, `outfit_id`, `product_id`, `rating`, `notes`, `created_at`)
- `wardrobe_items` (`id`, `customer_id`, `source_type` (`MANUAL` | `UPLOADED` | `AUREN_PURCHASE`), `linked_product_id`, `linked_order_item_id`, `category`, `garment_type`, `name`, `is_favourite`, `created_at`, `updated_at`)
- `wardrobe_item_images` (`id`, `wardrobe_item_id`, `storage_path`, `mime_type`, `file_size_bytes`, `sha256_hex`, `is_private`, `created_at`)
- `wardrobe_item_attributes` (`id`, `wardrobe_item_id`, `dominant_colors_json`, `pattern`, `silhouette`, `style`, `material`, `material_confirmed`, `ai_confidence`, `customer_confirmed`, `updated_at`)
- `wardrobe_outfits` (`id`, `customer_id`, `name`, `occasion`, `is_favourite`, `created_at`)
- `wardrobe_outfit_items` (`id`, `outfit_id`, `wardrobe_item_id`, `product_id`, `slot`)

### Visual Intelligence & Care (13.3 / 13.5)
- `image_generation_jobs` (`id`, `customer_id`, `outfit_id`, `provider`, `status`, `referenced_product_ids_json`, `output_asset_path`, `latency_ms`, `estimated_cost_usd`, `error_message`, `created_at`)
- `care_profiles` (`id`, `customer_id`, `order_item_id`, `product_id`, `care_summary`, `washing_guidance`, `drying_guidance`, `ironing_guidance`, `storage_guidance`, `created_at`)
- `care_reminders` (`id`, `care_profile_id`, `customer_id`, `channel`, `frequency_days`, `quiet_hours_start`, `quiet_hours_end`, `status` (`ACTIVE` | `PAUSED` | `CANCELLED`), `next_scheduled_at`, `created_at`)
