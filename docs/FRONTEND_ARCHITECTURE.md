# Frontend Architecture

The AUREN frontend is built with **Next.js 16 (App Router)**, **React 19**, **TypeScript**, and **Three.js** for interactive 3D garment and digital human visualization.

## Key Design & Routing Principles

1. **Same-Origin BFF Proxy**: Client components call `/api/commerce/*`, which proxies via `frontend/app/api/commerce/[...path]/route.ts` to the FastAPI backend (`/api/v1/*`), preserving `HttpOnly` authentication cookies and avoiding CORS exposure.
2. **Fluid Editorial Layout**: Uses a responsive viewport gutter (`--auren-page-gutter: clamp(16px, 2.2vw, 48px)`) across desktop, tablet, and mobile viewports (validated at 390px, 768px, 1024px, 1440px, 1920px, and 2048px+).
3. **Contextual Intelligence (No Global Chatbot Clutter)**: Intelligence capabilities are embedded directly inside relevant shopping flows—such as "Find Your Fit" on product detail pages, Digital Wardrobe in `/intelligence/wardrobe`, and Recovery Operations in `/atelier/recovery`—rather than a floating global chat overlay.

## Primary App Router Routes

| Route | Purpose |
|---|---|
| `/` | Editorial homepage and curated collections |
| `/shop` | Full 100-product catalogue with **Ready to Ship** filter, image-readiness grouping (`The Collection` followed by `Coming Soon`), sorting, and pagination |
| `/category/[slug]` | Department and category listings (`clothing`, `footwear`, `accessories`, `form`, `rituals`) |
| `/product/[slug]` | Product detail page with multi-colourway gallery, variant selector, editorial intelligence, authentic reviews, and contextual Fit Intelligence / 3D Try-On |
| `/account` | Customer authentication, Profile Intelligence dashboard, encrypted body measurement review, and order history |
| `/intelligence/wardrobe` | Digital Wardrobe management, AI-assisted classification confirmation, and outfit building |
| `/atelier/recovery` | Staff/Admin recovery operations view consuming `/api/v1/internal/recovery/admin-status` |
| `/checkout`, `/orders/[orderNumber]` | Checkout flow and privacy-protected order detail view (ownership-verified or guest receipt token) |

## Frontend Verification Toolchain

- `npx tsc --noEmit` — Static TypeScript type checking
- `npm run lint` — ESLint checks
- `npm run build` — Production Next.js build verification
- Playwright end-to-end suites for responsive layout, storefront grouping, and customer journeys
