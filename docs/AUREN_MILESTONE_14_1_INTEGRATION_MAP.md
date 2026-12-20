# AUREN Milestone 14.1 — Storefront Intelligence Integration Map

## 1. Audited Routes & Components

| Capability | Existing Standalone Route | Target Native Storefront Host | Reusable Backend / API |
|---|---|---|---|
| **Digital Wardrobe (13.1)** | `/intelligence/wardrobe` | `/account/wardrobe` + `/account` quick-link | `/api/v1/intelligence/wardrobe/*` |
| **Personal Stylist (13.2)** | `/intelligence/stylist` | PDP (`Complete the Look`), `/shop`, `/account/wardrobe`, `/wishlist` | `/api/v1/intelligence/stylist/*`, `/api/v1/products` |
| **AI Outfit Visualizer (13.3)** | `/intelligence/visualizer` | PDP (`Visualise this Look`), `/account/wardrobe`, `/wishlist` | `/api/v1/intelligence/visualizer/*` |
| **Fit Intelligence + Custom Fit (13.4)** | `/intelligence/fit` | PDP (`ProductPurchasePanel` → `FitRecommendationPanel` + `FindYourFitDrawer`), `/form/[slug]` | `/api/v1/intelligence/fit/*`, `/api/v1/products/{slug}/fit-recommendation` |
| **Post-Purchase Care (13.5)** | `/intelligence/care` | `/account/orders` + `/orders/[orderNumber]` + `/account` | `/api/v1/intelligence/care/*` |

## 2. Navigation Changes

- **Primary Header (`Header.tsx`)**: Remains strictly commercial departments (`New Arrivals`, `Clothing`, `Footwear`, `Accessories`, `Form`, `Rituals`) + `Search`, `Account`, `Saved`, `Bag`.
- **Footer (`Footer.tsx`)**: Remove standalone `/intelligence/wardrobe`, `/intelligence/stylist`, `/intelligence/visualizer`, `/intelligence/fit`, `/intelligence/care` links. Expose native account links (`Customer Account` → `/account`, `My Wardrobe` → `/account/wardrobe`, `Orders & Care` → `/account/orders`, `Wishlist` → `/wishlist`).
- **Compatibility**: Existing `/intelligence/*` routes remain live so existing bookmarks and Milestone 13.x regression tests continue to pass.

## 3. Reusable Native Integration Components

1. `components/intelligence/native/FitRecommendationPanel.tsx` — Inline PDP size finder & measurement profile status + Custom Fit eligibility link.
2. `components/intelligence/native/CompleteTheLook.tsx` — Contextual complementary purchasable products + inline `Visualise this Look` modal/panel.
3. `components/intelligence/native/StylistRecommendationSection.tsx` — Deterministic style strip for `/shop` and `/category/[slug]`.
