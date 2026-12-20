# Inventory & Commerce Workflows

AUREN enforces strict separation between **catalogue presentation**, **editorial readiness**, **curator approval**, and **commercial purchasability**.

## Commerce Order Lifecycle

```mermaid
stateDiagram-v2
    [*] --> CartValidated: Add to Bag (Stock Checked)
    CartValidated --> OrderCreated: Checkout & Atomic Stock Reserve
    OrderCreated --> PaymentCaptured: Payment Confirmed
    OrderCreated --> PaymentFailed: Gateway Rejection
    PaymentFailed --> OrderCancelled: Recovery / Timeout
    PaymentCaptured --> ShipmentRequested: Fulfilment Triggered
    ShipmentRequested --> Dispatched: Carrier Accepted
    ShipmentRequested --> ShipmentFailed: Carrier / Label Error
    ShipmentFailed --> ShipmentRetried: Bounded Recovery Action (shipment.retried)
    ShipmentRetried --> Dispatched: Retry Succeeded
    Dispatched --> Delivered: Order Complete
```

## Merchandising & Availability Rules

1. **Image-Readiness Grouping**: On `/shop` and `/category/[slug]`, products with approved, published primary imagery (`READY` / **The Collection**) are always presented before `COMING_SOON` products, with no intermixing.
2. **Authoritative Purchasability**: Only products that are curator-approved, `availability_state = AVAILABLE`, `is_purchasable = true`, and backed by positive `product_variants.stock_quantity` can be added to cart and checked out.
3. **Controlled Inventory Receiving**: `CURATOR` and `ADMIN` roles use `POST /api/v1/inventory/receive` to record stock receipts and atomically update variant stock levels with an audit trail.
4. **Enquiry-Only Presentation**: Curated catalogue products awaiting stock or imagery remain discoverable in presentation mode with product enquiry workflows rather than fabricated stock or pricing promises.
