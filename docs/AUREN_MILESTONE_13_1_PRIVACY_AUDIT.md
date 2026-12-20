# AUREN Intelligence — Milestone 13.1: Digital Wardrobe Privacy Audit

## 1. Consent Separation

- Extended `ConsentTypeLiteral` in `backend/app/commerce/schemas/privacy.py` with `WARDROBE_STORAGE` and `IMAGE_GENERATION` (kept strictly separate).
- Uploading or re-analysing garment photos requires active `WARDROBE_STORAGE` consent (`403 Forbidden` when absent).

## 2. Private Image Storage & Upload Hardening

- Stored in `backend/uploads/wardrobe_media/<customer_id>/<uuid>.<ext>` outside `frontend/public/`.
- Validated MIME (`image/jpeg`, `image/png`, `image/webp`), file size (`<= 5 MB`), and dimensions (`100–4096px`).
- JPEG EXIF metadata segments (`APP1`/`APP2`/`COM`) are stripped before disk persistence.
- Duplicate uploads by the same customer trigger `duplicate_warning=True` via SHA-256 check.
- Fixed `frontend/app/api/commerce/[...path]/route.ts` to proxy request bodies with `request.arrayBuffer()` instead of `request.text()`, preventing binary multipart corruption.

## 3. Ownership & Verified Purchase Controls

- Every endpoint in `backend/app/commerce/routers/wardrobe.py` requires `get_current_customer` and checks `resource.customer_id == customer.id` (`403 Forbidden` on cross-customer access, `Cache-Control: private, no-store` on image responses).
- `POST /api/v1/intelligence/wardrobe/from-order-item` verifies `Order.customer_id == customer.id` and `Order.payment_status IN ('PAID', 'SIMULATED_PAID')`.
- Deleting a wardrobe item soft-deletes the item and unlinks the private image file from disk.
