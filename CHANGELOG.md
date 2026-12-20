# Changelog — AUREN

## 2026-12-20 — Portfolio & Integration Closure
- Completed `BATCH-04` product imagery publication (32 newly published primary images across `BATCH-01`–`BATCH-04`).
- Implemented storefront `The Collection` (`READY`) and `Coming Soon` (`COMING_SOON`) two-section grouping.
- Implemented Inventory Management Foundation (Milestone 1): append-only `inventory_movements` ledger (migration `027`), `POST /api/v1/admin/inventory/receive`, and `/atelier/inventory`.
- Added `shipment.retried` outbox event emission and `/atelier/recovery` operational telemetry (`GET /api/v1/internal/recovery/admin-status`).
- Completed end-to-end deployment parity validation with RECON (`ACCEPTED_WITH_LIMITATIONS` due to unconfigured external LLM keys in Podman).
