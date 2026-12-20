# AUREN × RECON — Milestone 1.1: Integration Contract & Outbox Correctness Audit

**Audit Type**: READ-ONLY (no code, schema, migration, configuration, or test modifications were made)  
**Executive Verdict**: **CONDITIONAL PASS**

AUREN Milestone 1's transactional outbox (`commerce_outbox_events`), `AurenKafkaOutboxPublisher`, and demo fault-injection guards are implemented correctly and verified. Two integration-contract gaps in RECON's consumer/analytics handlers and one event-ID distinction for duplicate-event testing must be addressed in **Milestone 2** before end-to-end AUREN -> RECON autonomous incident investigation operates cleanly.

---

## 1. Transactional Outbox Correctness

| Check | Status | Code Evidence |
|---|---|---|
| Business mutations & outbox commit/roll back together | **PASS** | `place_order()` (`AUREN/backend/app/commerce/services/order_service.py:441-492`) stages `payment.succeeded` and `order.created` via `enqueue_outbox_event(session, ...)` before `await session.commit()`. On exception, `await session.rollback()` (`line 502`) rolls back partial mutations. |
| Fault outbox written only after rollback | **PASS** | `order_creation_failed`, `payment_failed`, `inventory_reservation_failed` set `fault_outbox_args`, raise, roll back the checkout tx, and commit only the fault outbox event (`order_service.py:501-505`). Failed order creation never emits `order.created`. |
| No publish before DB commit | **PASS** | `place_order()` and `update_order_fulfilment()` never call `AurenKafkaOutboxPublisher`; publishing occurs exclusively in the background `_run_loop()` polling committed rows (`outbox_service.py:155-161`). |
| Broker ack before `PUBLISHED` | **PASS** | `publish_pending_batch()` (`outbox_service.py:197-227`) waits for `await self._producer.send_and_wait(...)` (`acks="all"`, `enable_idempotence=True`) before updating `status = "PUBLISHED"` and `published_at`. |
| Retries & stale `CLAIMED` recovery | **PASS** | Bounded retries with exponential backoff + jitter (`0.05 * 2**attempt + jitter`); `retry_count >= retry_limit` transitions to `FAILED`; `_claim_pending()` reclaims `CLAIMED` rows older than `stale_seconds=60` (`outbox_service.py:163-187`). |
| Concurrent publisher safety | **CONDITIONAL** | PostgreSQL uses `SELECT ... FOR UPDATE SKIP LOCKED` (`outbox_service.py:178-179`), safe for concurrent publishers. SQLite lacks `SKIP LOCKED` (acceptable for single-worker local dev only). |
| Crash after broker ack, before DB update | **PASS** | Row remains `CLAIMED` -> reclaimed after `stale_seconds=60` -> republished with the same `event_id` so RECON's `(consumer_group, event_id)` deduplicates it. |

---

## 2. RECON Event Contract Compatibility

Comparison of AUREN's `build_recon_envelope()` (`AUREN/backend/app/commerce/services/outbox_service.py:39-57`) against RECON's `validate_event_envelope()`, `_handle_incident_investigation()`, `_handle_analytics()`, and `_handle_notifications()` (`RECON/backend/app/services/kafka_consumer.py:35-136`):

| Field | AUREN Output | RECON Expectation | Compatibility |
|---|---|---|---|
| `event_id` | UUID string | Required non-empty string; used in `(consumer_group, event_id)` | **COMPATIBLE** |
| `event_version` / `schema_version` | `"1.0"` (both present) | `schema_version` or `event_version` == `"1.0"` | **COMPATIBLE** |
| `producer` | `"AUREN"` | Informational string | **COMPATIBLE** |
| `event_type` | `payment.succeeded`, `payment.failed`, `order.created`, `inventory.reservation_failed`, `shipment.creation_failed` | `_handle_analytics` checks `TRANSACTION*`, `ORDER*`, `RECOVERY*`, `INCIDENT*` | **PARTIAL GAP**: `payment.*` does not increment `transactions_events_total`; `inventory.*` / `shipment.*` only increment `events_processed_total`. |
| `occurred_at` | ISO-8601 UTC timestamp | Optional ISO timestamp | **COMPATIBLE** |
| `correlation_id` | `X-Correlation-ID` or UUID | Used for cross-system correlation | **COMPATIBLE** |
| `merchant_reference` | `AUR-YYYY-XXXXXX` | Matched against `Order.merchant_reference` / `Transaction.merchant_reference` | **COMPATIBLE** |
| `currency` | `"INR"` | `"INR"` | **COMPATIBLE** |
| `amount_paise` & `amount` | `int` paise + `Decimal` INR string (`"5249.00"`) | `Transaction.amount` expects `Decimal` INR | **COMPATIBLE** |
| `transaction_id` | `pay_auren_*` for payment/order; `None` for `inventory.reservation_failed` & `shipment.creation_failed` | `_handle_incident_investigation` looks up `db.get(Transaction, txn_id)` and **returns early if missing**! | **BLOCKER FOR MILESTONE 2**: RECON does not yet project/upsert external AUREN events into `transactions`/`orders`. |

---

## 3. Six-Scenario Lifecycle Trace

1. **Payment succeeds + order creation succeeds**:
   - DB: `Order` (`SIMULATED_PAID`, `CONFIRMED`), `OrderItem`s, decremented `ProductVariant.stock_quantity`, cleared `CartItem`s.
   - Outbox/Kafka: `payment.succeeded` (`recon.transactions.events`) + `order.created` (`recon.orders.events`), shared `correlation_id` & `merchant_reference`.
   - Expected RECON interpretation (after M2 projection): Reconciled, 0 incidents.
2. **Payment succeeds, order creation fails (`demo_fault="order_creation_failed"`)**:
   - DB: Checkout rolled back (`0` `Order` rows, stock restored).
   - Outbox/Kafka: Only `payment.succeeded` (`recon.transactions.events`); **no** `order.created`.
   - Expected RECON interpretation: `MISSING_ORDER` incident -> `RECONSTRUCT_ORDER` recommendation (requires human approval).
3. **Payment fails (`simulate_payment=false` or `demo_fault="payment_failed"`)**:
   - DB: Checkout rolled back (`0` `Order` rows).
   - Outbox/Kafka: `payment.failed` (`recon.transactions.events`).
   - Expected RECON interpretation: `FAILED_PAYMENT` (no order reconstruction, no refund).
4. **Inventory reservation fails (insufficient stock or `demo_fault="inventory_reservation_failed"`)**:
   - DB: Checkout rolled back (`0` `Order` rows, stock unchanged).
   - Outbox/Kafka: `inventory.reservation_failed` (`recon.orders.events`, `aggregate_type="inventory"`).
   - Expected RECON interpretation: `INVENTORY_CONFLICT` / stock investigation (Milestone 2 handler needed).
5. **Shipment creation fails (`demo_fault="shipment_creation_failed"` on `/fulfilment`)**:
   - DB: Fulfilment transition aborted; existing `Order` remains `CONFIRMED`.
   - Outbox/Kafka: `shipment.creation_failed` (`recon.orders.events`, `aggregate_type="shipment"`).
   - Expected RECON interpretation: `FULFILMENT_FAILURE` -> `RETRY_SHIPMENT` recommendation (Milestone 2 handler needed).
6. **Duplicate payment-event delivery (`demo_fault="duplicate_payment_event"`)**:
   - DB: Single `Order` created.
   - Outbox/Kafka: Two `payment.succeeded` rows with **distinct `event_id`s** and identical `provider_transaction_id` & `merchant_reference`.
   - Expected RECON interpretation: Simulates duplicate upstream business event (whereas broker redelivery reuses the same `event_id` and is dropped by `ConsumerProcessedEvent`). Milestone 2 must ensure duplicate `provider_transaction_id` does not create duplicate `Transaction` rows or unsupported refunds.

---

## 4. Fault Injection & Security Findings

- **Disabled by default**: `AUREN_DEMO_FAULT_INJECTION_ENABLED` defaults to `false` (`AUREN/backend/app/core/config.py:165`); ordinary checkout requests with `demo_fault=None` are unaffected, and any non-null `demo_fault` returns `400` when disabled.
- **Production lock**: `config.py:163-167` forces `demo_fault_injection_enabled=False` whenever `ENVIRONMENT=production`, regardless of env var.
- **No PII / Secrets**: Outbox payloads contain no customer `email`, `phone`, or `shipping_address` (`test_checkout_outbox_atomicity_correlation_and_no_pii` verified).
- **Non-production scope**: Local tests ran on SQLite (`aiosqlite`) + single-broker KRaft Kafka; this does not constitute production HA/multi-broker readiness.

---

## 5. Exact Blockers & Minimal Corrections for Milestone 2

1. **RECON External Event Projection (`RECON/backend/app/services/kafka_consumer.py`)**: Update `_handle_incident_investigation` to upsert/project incoming `AUREN` `Transaction` (`payment.succeeded`, `payment.failed`) and `Order` (`order.created`) records and handle `inventory.reservation_failed` / `shipment.creation_failed` instead of returning early when `db.get(Transaction, txn_id)` is `None`.
2. **RECON Analytics Prefix Mapping (`RECON/backend/app/services/kafka_consumer.py`)**: Map `PAYMENT.` to `transactions_events_total` in `_handle_analytics`.
3. **AUREN Internal Recovery & Verification APIs + RECON External Executor**: Implement authenticated `/api/v1/internal/recovery/*` in AUREN and wire RECON's `RecoveryExecutor` / `_verify_locked` to call them.

---

**Confirmation**: No application code, database schemas, migrations, configuration, or tests were modified during this Milestone 1.1 audit.
