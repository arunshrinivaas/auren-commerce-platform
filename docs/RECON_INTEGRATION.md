# RECON Integration

AUREN integrates with the **RECON Autonomous Recovery Platform** (`recon-autonomous-recovery-platform`) over two clean boundaries: asynchronous domain events via Kafka and synchronous, authenticated recovery APIs under `/api/v1/internal/recovery/*`.

## AUREN–RECON Integration Topology

```mermaid
flowchart LR
    AUREN_DB["AUREN DB + Outbox"] -->|"Domain Events (Kafka)"| RECON_C["RECON Event Consumer"]
    RECON_C --> RECON_AI["RECON Investigation & Root-Cause Engine"]
    RECON_AI -->|"Read-Only Diagnostics (HMAC)"| AUREN_API["GET /api/v1/internal/recovery/*"]
    RECON_AI -->|"Propose Recovery Plan"| Operator["Human Operator Approval"]
    Operator -->|"Approved Action"| RECON_EX["RECON Bounded Executor"]
    RECON_EX -->|"POST /shipments/{order}/retry (HMAC + Idempotency Key)"| AUREN_API
    AUREN_API -->|"Emits shipment.retried"| AUREN_DB
    AUREN_UI["/atelier/recovery"] -->|"GET /internal/recovery/admin-status"| AUREN_API
```

## Integration Endpoints in AUREN

Located in `backend/app/commerce/routers/internal_recovery.py`:

- `GET /api/v1/internal/recovery/orders/{order_number}` — Returns authoritative order, payment, and shipment state for RECON incident investigation.
- `POST /api/v1/internal/recovery/shipments/{order_number}/retry` — Executes a bounded shipment retry on eligible failed shipments, records an idempotency key, and emits `shipment.retried` into `outbox_events`.
- `GET /api/v1/internal/recovery/admin-status` — Exposes recovery health and incident integration status to authorized `ADMIN` users on `/atelier/recovery`.

## Security Controls

- All service-to-service calls from RECON require both a valid `RECON_SERVICE_TOKEN` bearer/header credential and a timestamped HMAC-SHA256 request signature (`RECON_HMAC_SECRET`).
- Demo fault injection (`AUREN_DEMO_FAULT_INJECTION_ENABLED`) is disabled by default and must never be enabled in production.
