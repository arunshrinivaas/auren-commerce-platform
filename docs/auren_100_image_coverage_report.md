# AUREN — 100-Product Image Coverage Report

**Audit Script**: [audit_images_100.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/audit_images_100.py)  
**Machine-Readable Matrix**: [auren_100_product_image_audit.csv](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/auren_100_product_image_audit.csv)  
**Missing Generation Manifest (79 SKUs)**: [auren_missing_image_generation_manifest.json](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/auren_missing_image_generation_manifest.json)

## 1. Executive Summary (`100` Products Audited)

| Metric | Count | Notes |
| :--- | :---: | :--- |
| **Actual Catalogue Product Count** | **100** | Clothing `35`, Form `5`, Rituals `20`, Footwear `10`, Accessories `30` |
| **Products with Complete Coverage (`COMPLETE`)** | **0** | All 10 `APPROVED` products have `1` photographed colourway and `1–2` unphotographed secondary colourways |
| **Products with Verified Production Gallery + Missing Colourways (`MISSING_COLOURWAY_IMAGES`)** | **10** | All 10 `APPROVED` Clothing products have 3–4 genuine gallery views on disk and in DB |
| **Products with Primary Concept Image Only (`MISSING_GALLERY`)** | **11** | All 5 Form Underwear SKUs + 6 Rituals SKUs have unique `concepts/<slug>/front.jpg` |
| **Products Using `Concept Study` Fallback (`CONCEPT_FALLBACK`)** | **79** | 25 Clothing + 14 Rituals + 10 Footwear + 30 Accessories `COMING_SOON` SKUs |
| **Broken Paths / Missing Files / Invalid Images** | **0** | `broken_paths = []`, `invalid_images = []` |
| **Duplicate Mappings / Unmapped Files on Disk** | **0** | Every file under `products/` and `concepts/` maps uniquely to 1 SKU |

## 2. Department Coverage Breakdown

| Department | Total SKUs | Valid Primary Asset | `Concept Study` Fallback | Missing Colourways | Missing Gallery Views |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **AUREN Clothing** | 35 | 10 (`APPROVED`) | 25 (`COMING_SOON`) | 10 *(secondary swatches)* | 25 *(pending concept generation)* |
| **AUREN Form** | 5 | 5 (`COMING_SOON`) | 0 | 5 *(single concept view)* | 5 *(primary only)* |
| **AUREN Rituals** | 20 | 6 (`COMING_SOON`) | 14 (`COMING_SOON`) | — | 20 *(6 primary only, 14 fallback)* |
| **AUREN Footwear** | 10 | 0 | 10 (`COMING_SOON`) | 10 | 10 |
| **AUREN Accessories** | 30 | 0 | 30 (`COMING_SOON`) | 30 | 30 |
| **Total** | **100** | **21** | **79** | — | — |

## 3. Browser & API Verification Results
- **API**: `/api/v1/products` and `/api/v1/products/{slug}` return valid `image_path`s for all 21 imaged products and clean `null` + `Concept Study` provenance for the 79 fallback SKUs.
- **Playwright Verification (`1440×900` & `390×844`)**:
  - Tested homepage, all 5 department filters (`clothing`, `form`, `rituals`, `footwear`, `accessories`), representative PDPs in all 5 departments (`fine-merino-crewneck`, `premium-boxer-brief`, `daily-facial-cleanser`, `penny-loafer`, `fine-curb-chain`), colourway switching (`Stone` on `fine-merino-crewneck`), and mobile `390×844`.
  - **Broken `<img>` tags**: `0` | **Failed image/CSS/JS network requests**: `0` | **Console errors**: `0` | **Horizontal overflow**: `false`.
