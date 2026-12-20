# AUREN — Milestone 17.0 Catalogue Readiness Audit

## 1. 100-Product & 536-Variant Breakdown (`auren_commerce.db`)

| Department | Categories | Total Products | `APPROVED` (Purchasable) | `COMING_SOON` (By Enquiry) |
|---|---|---:|---:|---:|
| `clothing` | 7 (`accessories`, `denim`, `knitwear`, `outerwear`, `shirts`, `t-shirts`, `trousers`) | 35 | 10 | 25 |
| `accessories` | 5 (`bags-and-carry`, `everyday-accessories`, `eyewear`, `jewellery`, `leather-objects`) | 30 | 0 | 30 |
| `rituals` | 5 (`body-care`, `fragrance`, `grooming-tools`, `hair-styling`, `skincare`) | 20 | 0 | 20 |
| `footwear` | 3 (`boots-and-sandals`, `loafers-and-derbies`, `sneakers`) | 10 | 0 | 10 |
| `form` | 1 (`underwear`) | 5 | 0 | 5 |
| **Total** | **21** | **100** | **10** | **90** |

## 2. Stock, Pricing & Attribute Completeness

- **Variants (`536` total)**:
  - `86` variants (`10` approved Clothing products) have `stock_quantity >= 4` (`1,184` total units).
  - `450` variants (`90` `COMING_SOON` products) have `stock_quantity = 0` (`positive_stock_coming_soon = 0`).
- **Pricing**: All `100` products have positive INR prices (`₹1,100` to `₹26,500`; mean `₹7,915`).
- **Descriptions, Care & Fit**: `0` missing `description`, `0` missing `fabric_and_care`, `0` missing `fit_notes`, and `0` remaining `"Proposed Concept"` internal planning strings.
- **Image Gallery Completeness**:
  - `4` images: `8` products (approved RTW)
  - `3` images: `2` products (approved RTW)
  - `1` image: `23` products (concept imagery)
  - `0` images: `67` products (honest `"AUREN · Archival Specification — By Enquiry"` fallback plate; queued in `docs/milestone-16.1-image-completion-backlog.md`).
- **Reviews**: `1,000` `SYNTHETIC_DEMO` rows (`is_demo=1`) hidden by `enable_demo_reviews=False`; `0` genuine customer reviews.
