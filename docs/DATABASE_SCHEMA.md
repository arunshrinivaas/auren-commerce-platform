# Database Schema

AUREN uses **SQLAlchemy 2.0 (async)** with **SQLite** (`backend/auren_commerce.db`) as the default local-first database and forward-only numbered SQL migrations under `backend/migrations/`.

## Core Domain Entity Groups

### 1. Catalogue, Variants & Imagery
- `products`: 100 curated products across Clothing, Footwear, Accessories, Form, and Rituals. Tracks `availability_state` (`AVAILABLE`, `UNAVAILABLE`, `INACTIVE`), `is_purchasable`, `curation_status`, and editorial attributes.
- `product_variants`: 536 SKU-level variants with size, colourway, price, and `stock_quantity`.
- `product_images`: Primary and secondary colourway imagery mapped to `frontend/public/images/concepts/<slug>/`.
- `inventory_receipts` / `inventory_ledger`: Audit trail for `CURATOR` / `ADMIN` stock receiving and order reservations.

### 2. Customer, Privacy & Measurements
- `customers`: Authenticated accounts with Argon2/bcrypt password hashes, roles (`CUSTOMER`, `CURATOR`, `ADMIN`), and profile metadata.
- `customer_measurement_profiles`: AES-256-GCM encrypted body measurements (height, chest, waist, hip, shoulder, inseam, arm length), provenance, and confidence scores.
- `customer_consents`: Granular opt-in/opt-out records for personalisation, camera/video capture, and care notifications.
- `customer_preferences`: Structured style, colour, silhouette, fit, and occasion preferences.

### 3. Commerce, Orders & Outbox
- `carts` / `cart_items`: Persistent shopping bags.
- `orders` / `order_items`: Order records with `order_number`, `customer_id`, hashed `guest_receipt_token` (constant-time verified), payment status, and fulfilment status.
- `outbox_events`: Transactional outbox table storing canonical `auren.commerce.event.v1` JSON payloads, delivery state, retry count, and Kafka partition metadata.

### 4. Intelligence & Wardrobe
- `wardrobe_items` / `wardrobe_outfits`: Owned AUREN and external garments with private media references.
- `intelligence_tasks` / `intelligence_approvals` / `execution_traces`: TaskGateway orchestration state, human-in-the-loop workflow approvals, and audit trails.

## Entity Relationship Overview

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    CUSTOMERS ||--o| CUSTOMER_MEASUREMENT_PROFILES : owns
    CUSTOMERS ||--o{ WARDROBE_ITEMS : curates
    CUSTOMERS ||--o{ CUSTOMER_CONSENTS : grants
    PRODUCTS ||--o{ PRODUCT_VARIANTS : has
    PRODUCTS ||--o{ PRODUCT_IMAGES : displays
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDER_ITEMS }o--|| PRODUCT_VARIANTS : references
    ORDERS ||--o{ OUTBOX_EVENTS : emits
```
