# API Reference

All backend endpoints are served under `/api/v1` (and proxied by Next.js at `/api/commerce/*`). Interactive OpenAPI documentation is available at `http://localhost:8000/docs` when running locally.

## Key Endpoint Groups

### Health & System
- `GET /api/v1/health` — Backend liveness and subsystem readiness (`database`, `kafka`, `storage`).

### Catalogue & Merchandising
- `GET /api/v1/products` — Paginated product listing with `department`, `category`, `search`, `ready_to_ship`, and `sort` parameters. Returns `image_readiness` (`READY` vs `COMING_SOON`) and authoritative `availability_state`.
- `GET /api/v1/products/{slug}` — Full product detail, variants, colourway images, editorial intelligence, and `fabric_and_care`.
- `GET /api/v1/reviews/product/{product_id}` — Verified customer reviews (synthetic/demo reviews are strictly excluded).

### Authentication & Account
- `POST /api/v1/account/register` — Create customer account and issue `HttpOnly` session cookie.
- `POST /api/v1/account/login` — Authenticate customer and issue session cookie.
- `GET /api/v1/account/me` — Return authenticated customer profile and intelligence preferences.
- `POST /api/v1/account/logout` — Clear session cookie.

### Cart, Checkout & Orders
- `GET /api/v1/cart`, `POST /api/v1/cart/items` — Manage shopping bag with live variant stock validation.
- `POST /api/v1/checkout` — Create order, reserve stock atomically, and write `order.created` / `payment.*` to `outbox_events`.
- `GET /api/v1/orders/{order_number}` — Privacy-hardened order retrieval requiring authenticated ownership or a valid `guest_receipt_token`.

### Inventory & Curation (`CURATOR` / `ADMIN`)
- `POST /api/v1/inventory/receive` — Record stock receipts for approved products and update variant `stock_quantity`.
- `POST /api/v1/curation/products/{product_id}/review` — Approve or reject catalogue products for commercial publication.

### Intelligence, Fit, Wardrobe & Try-On
- `POST /api/v1/intelligence/tryon/video-capture` — Process consented multi-view capture frames, run MediaPipe + Meta MHR identity fitting, and return measurements with confidence scores.
- `POST /api/v1/intelligence/fit/recommend` — Deterministic size recommendation using encrypted customer measurements and garment specs.
- `GET / POST /api/v1/intelligence/wardrobe` — Manage Digital Wardrobe items and outfit compositions.
- `POST /api/v1/intelligence/stylist/recommend` — Occasion-based outfit composition grounded in wardrobe + catalogue availability.

### Internal Recovery Integration (RECON)
- `GET /api/v1/internal/recovery/orders/{order_number}` — Read-only order diagnostic snapshot for RECON (requires service auth + HMAC).
- `POST /api/v1/internal/recovery/shipments/{order_number}/retry` — Bounded, idempotent shipment retry that emits `shipment.retried` via `outbox_events`.
- `GET /api/v1/internal/recovery/admin-status` — Recovery integration status for `/atelier/recovery` (`ADMIN` or service auth).
