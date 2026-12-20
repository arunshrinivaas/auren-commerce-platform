# AUREN Milestone 13.3 — AI Outfit Visualizer Privacy Audit

## 1. Customer Ownership & Private Storage

- Every `/api/v1/intelligence/visualizer/*` endpoint requires `get_current_customer`.
- Wardrobe item references and `stylist_outfit_id` references enforce `customer_id == customer.id` (`403 Forbidden` on cross-customer access).
- Generated images are stored outside `frontend/public/` in `backend/uploads/visualizer_media/<customer_id>/<viz_id>.png` and served only via `GET /api/v1/intelligence/visualizer/{id}/image` with `Cache-Control: private, no-store`.
- Deleting a visualisation (`DELETE /api/v1/intelligence/visualizer/{id}`) soft-deletes the record and unlinks the private image file on disk.

## 2. Measurement, Photo & Training Boundaries

- No personal customer photos are uploaded or sent to external providers in this release.
- Raw or encrypted body measurements (`customer_measurement_profiles`) are never included in generation prompts.
- All outputs include explicit disclosure: *"Editorial outfit visualisation for styling reference only. Not a guaranteed physical fit, fabric simulation, or authentic product photograph."*
