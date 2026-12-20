# AUREN — Milestone 3: Wishlist & Saved Collections Test Report

## 1. Automated Backend Verification
- **Command**: `cd backend && PYTHONPATH=. .venv/bin/pytest -q`
- **Result**: `37 passed, 3 warnings in 13.92s` (0 failed, 0 skipped).
- **Wishlist Coverage** (`backend/tests/test_wishlist.py` & `backend/tests/test_phase1_migrations.py`):
  - Migration `010_wishlist_and_collections` schema & integrity checks.
  - Add/remove, idempotent duplicate prevention, invalid product `404`, and `COMING_SOON` product preservation.
  - Guest persistence via opaque `X-Wishlist-Session` token and automatic guest-to-customer merge on registration/login.
  - Cross-customer collection ownership isolation (`404` on foreign collection access) and default Wishlist deletion protection (`400`).
  - Guest mutation rate limiting (`429`) and transaction rollback on duplicate collection name.

## 2. Frontend Static & Production Build Verification
- **TypeScript (`cd frontend && npx tsc --noEmit`)**: Passed (0 errors).
- **ESLint (`cd frontend && npm run lint`)**: Passed (0 errors, 4 pre-existing `@next/next/no-img-element` warnings).
- **Production Build (`cd frontend && npm run build`)**: Passed cleanly, including `/wishlist`.

## 3. Browser E2E Verification (Playwright)
- **Command**: `cd frontend && npx playwright test e2e/wishlist.spec.ts --reporter=list`
- **Result**: `3 passed (10.2s)` (0 failed, 0 skipped).
- **Verified Scenarios**:
  1. **Product Card, PDP (Coming Soon), Header Count & `/wishlist` Collection CRUD (`1440×900`)**:
     - Toggled wishlist on `/shop?q=Boxy%20Poplin`, verified `header-wishlist-count` updated to `(1)` and persisted across reload.
     - Toggled wishlist on Coming Soon PDP `/products/classic-woven-boxer`, verified `(2)` count.
     - Verified both items on `/wishlist`, created/renamed/deleted a custom collection, and removed an item.
  2. **Guest-to-Customer Merge on Registration/Login (`1440×900`)**:
     - Saved item as guest, registered via `/account`, navigated to `/wishlist`, verified guest banner cleared and item merged into customer's Wishlist.
  3. **Mobile Responsiveness (`390×844`)**:
     - Verified `/wishlist` and mobile header render cleanly with zero horizontal overflow (`document.documentElement.scrollWidth <= window.innerWidth`) and zero header overlap.

## 4. Visual Artifacts
- `wishlist_page_1440.png`
- `wishlist_mobile_390.png`
