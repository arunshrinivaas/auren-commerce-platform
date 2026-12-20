# Event-Driven Architecture

AUREN publishes canonical commerce lifecycle events to Apache Kafka (or Redpanda) using a **Transactional Outbox** pattern so database state changes and emitted events never diverge.

## Transactional Outbox & Kafka Event Flow

```mermaid
sequenceDiagram
    participant Client as Storefront / Staff API
    participant Service as Commerce Service
    participant DB as SQLite / PostgreSQL
    participant Worker as Outbox Relay Worker
    participant Kafka as Kafka (auren.commerce.events.v1)
    participant RECON as RECON Consumer

    Client->>Service: Checkout / Payment / Shipment Action
    Service->>DB: BEGIN TRANSACTION
    Service->>DB: Update Orders / Inventory / Shipments
    Service->>DB: INSERT INTO outbox_events (status='PENDING')
    Service->>DB: COMMIT
    Worker->>DB: Poll PENDING outbox_events
    Worker->>Kafka: Publish canonical envelope (order_number key)
    Worker->>DB: Mark outbox_events status='PUBLISHED'
    Kafka->>RECON: Deliver event for incident correlation & lifecycle tracking
```

## Canonical Event Contract

Events follow the versioned envelope `auren.commerce.event.v1` with deterministic `event_id`, `event_type`, `occurred_at`, `order_number`, `correlation_id`, and `payload`:

- `order.created`
- `payment.authorized`, `payment.captured`, `payment.failed`
- `shipment.requested`, `shipment.dispatched`, `shipment.failed`, `shipment.retried`
- `inventory.reserved`, `inventory.received`

## Partitioning & Ordering

Events are keyed by `order_number` so all lifecycle transitions for a single order land on the same Kafka partition in causal order, enabling idempotent downstream projection in RECON.
