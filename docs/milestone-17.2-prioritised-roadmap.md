# AUREN — Milestone 17.2 Prioritised Implementation Roadmap

| ID | Priority | Scope | Affected Modules | Complexity |
|---|---|---|---|---|
| `UX-01` | **P1** | Live Header search autocomplete (debounced `/api/v1/products?q=...&page_size=5` dropdown with Ready-to-Ship badge & price) | `frontend/components/layout/Header.tsx` | Low (0.5 day) |
| `PE-03` | **P2** | Direct size-select + `"Add to Bag"` on `/wishlist` and `/compare` for purchasable items | `WishlistPageClient.tsx`, `ComparePageClient.tsx` | Medium (1 day) |
| `UX-02` | **P2** | Subtle `"Ready to Ship"` badge on `ProductCard` for immediately purchasable items alongside `"By Enquiry"` | `frontend/components/product/ProductCard.tsx` | Low (0.25 day) |
| `PE-01` / `PE-02` | **P1** | Secondary colourway photography (`12` RTW colourways) & `67` `COMING_SOON` product images | `product_images`, image-gen quota | Phased (quota-dependent) |

## Recommended Implementation Sequence

1. **Milestone 17.2 Phase 1 (Immediate Free-Stack UX Polish)**:
   - Implement `UX-01` (Header live search autocomplete), `UX-02` (`ProductCard` `"Ready to Ship"` clarity), and `PE-03` (direct `"Add to Bag"` from `/wishlist` and `/compare`), verified with TypeScript, ESLint, production build, and Playwright desktop/mobile tests.
2. **Milestone 17.2 Phase 2 (Quota-Dependent Visual Completion)**:
   - Execute `PE-01` (`12` approved RTW colourways) followed by `PE-02` (`13` Clothing `COMING_SOON` SKUs first) once image-generation quota is available.

**Recommendation: ACCEPT BASELINE** — ready to implement Milestone 17.2 Phase 1 upon your approval.
