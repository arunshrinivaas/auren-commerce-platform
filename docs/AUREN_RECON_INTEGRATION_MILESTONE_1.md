# AUREN × RECON — Integration Milestone 1: Transactional Outbox, Kafka Publishing & Controlled Fault Injection

## 1. Summary

Implemented reliable, transactional outbox event publishing from **AUREN** (`backend/app/commerce/`) to **RECON**'s Apache Kafka topics (`recon.transactions.events`, `recon.orders.events`) without modifying RECON, merging databases, or introducing Redis/new infrastructure.

- **Atomic Outbox**: `CommerceOutboxEvent` (`commerce_outbox_events`) is written in the exact same SQLAlchemy transaction as `Order`, `OrderItem`, and `ProductVariant.stock_quantity` / `FormFabricMaterial` mutations.
- **Background Kafka Publisher**: `AurenKafkaOutboxPublisher` (`aiokafka`, `acks="all"`, `enable_idempotence=True`) drains `PENDING` rows asynchronously, marks `PUBLISHED` only after broker acknowledgement, retries with bounded exponential backoff + jitter, and recovers stale `CLAIMED` rows.
- **Safe Local Mode**: Disabled by default (`RECON_KAFKA_ENABLED=false`).
- **Demo Fault Injection**: Five controlled fault switches (`payment_failed`, `order_creation_failed`, `inventory_reservation_failed`, `shipment_creation_failed`, `duplicate_payment_event`) gated behind `AUREN_DEMO_FAULT_INJECTION_ENABLED=true` and strictly rejected (`400`) by default and in `production`.

---

## 2. Changed & Created Files (AUREN)

- **[outbox.py (model)](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/models/outbox.py)** & **[models/__init__.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/models/__init__.py)**: Added `CommerceOutboxEvent` (`commerce_outbox_events`).
- **[runner.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/migrations/runner.py)**: Added idempotent migration `025_commerce_outbox_events`.
- **[config.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/core/config.py)** & **[requirements.txt](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/requirements.txt)**: Added `aiokafka`, `RECON_KAFKA_ENABLED`, `RECON_KAFKA_BOOTSTRAP_SERVERS`, `RECON_KAFKA_CLIENT_ID`, `RECON_KAFKA_PUBLISH_TIMEOUT`, `RECON_KAFKA_RETRY_LIMIT`, and `AUREN_DEMO_FAULT_INJECTION_ENABLED` (forced `False` in `production`).
- **[outbox_service.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/services/outbox_service.py)**: Added `enqueue_outbox_event`, `route_recon_topic`, `build_recon_envelope`, and `AurenKafkaOutboxPublisher`.
- **[order.py (schema)](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/schemas/order.py)**, **[checkout.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/routers/checkout.py)**, **[order_service.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/services/order_service.py)**, **[main.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/main.py)**: Propagated `X-Correlation-ID`, wired atomic outbox events & demo fault switches, and integrated `auren_outbox_publisher` into FastAPI `lifespan`.
- **[test_milestone1_outbox_kafka.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/tests/test_milestone1_outbox_kafka.py)** & **[test_phase1_migrations.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/tests/test_phase1_migrations.py)**: Added Milestone 1 tests and updated migration list.

---

## 3. Event Envelope Example (PII-Free, RECON-Compatible)

```json
{
  "event_id": "2c8d3d44-...",
  "event_type": "payment.succeeded",
  "schema_version": "1.0",
  "event_version": "1.0",
  "producer": "AUREN",
  "aggregate_type": "payment",
  "aggregate_id": "pay_auren_...",
  "transaction_id": "pay_auren_...",
  "merchant_reference": "AUR-2026-AB12CD",
  "correlation_id": "corr-...",
  "occurred_at": "2026-12-18T15:05:00+00:00",
  "currency": "INR",
  "amount_paise": 524900,
  "payload": {
    "source_system": "AUREN",
    "provider_transaction_id": "pay_auren_...",
    "merchant_reference": "AUR-2026-AB12CD",
    "order_id": "...",
    "amount_paise": 524900,
    "amount": "5249.00",
    "currency": "INR",
    "payment_status": "SUCCEEDED"
  }
}
```

---

## 4. Test Results

Command:
```bash
cd "/Users/arun/Documents/Projects/AUREN - ECommerce/backend"
RECON_RUN_KAFKA_TESTS=1 .venv/bin/python -m pytest tests/test_commerce_api.py tests/test_phase1_migrations.py tests/test_milestone1_outbox_kafka.py -v
```
Result: **17 passed in 10.82s** (0 failed, 0 skipped), including:
- `test_checkout_outbox_atomicity_correlation_and_no_pii` (PASSED)
- `test_demo_fault_injection_restrictions_and_all_5_faults` (PASSED)
- `test_publisher_broker_failure_retry_and_stale_recovery` (PASSED)
- `test_real_kafka_publish_roundtrip_from_auren` (PASSED against real Kafka on `127.0.0.1:9092`)
- All 10 existing `test_commerce_api.py` tests & all 3 `test_phase1_migrations.py` tests (PASSED)

---

## 5. Startup Commands

```bash
cd "/Users/arun/Documents/Projects/AUREN - ECommerce/backend"
RECON_KAFKA_ENABLED=true \
RECON_KAFKA_BOOTSTRAP_SERVERS=127.0.0.1:9092 \
AUREN_DEMO_FAULT_INJECTION_ENABLED=true \
.venv/bin/uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

---

## 6. Unresolved / Next Milestone Items

- **RECON consumer projection & AUREN internal recovery endpoints** are scoped for Milestone 2 (intentionally excluded from Milestone 1).
- `aiokafka` was installed in AUREN's `.venv` and added to `backend/requirements.txt`.
