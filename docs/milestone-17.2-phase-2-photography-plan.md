# AUREN — Milestone 17.2 Phase 2 Product Photography Plan

**Status**: Read-Only Preparation Complete — Awaiting Approval Before Image Production

## 1. Current Asset Inventory (`auren_commerce.db`)

- **Approved Ready-to-Wear (`10` products, `22` colourways)**:
  - `10/22` primary colourways photographed (`38` studio images in `frontend/public/images/products/<slug>/`: `front.jpg`, `angle.jpg`, `detail.jpg`, `editorial.jpg`).
  - **`12/22` secondary colourways missing dedicated photography** (currently using the Studio Reference fallback notice in `ProductGallery.tsx`).
- **Enquiry-Only (`COMING_SOON`, `90` products)**:
  - `23` products have primary concept imagery (`frontend/public/images/concepts/<slug>/front.jpg`).
  - **`67` products have `0` `product_images` rows** (`13` Clothing, `10` Footwear, `14` Rituals, `30` Accessories), currently using the `"AUREN · Archival Specification — By Enquiry"` fallback plate.

## 2. Photography & Visual Specification

- **Format & Aspect Ratio**: `3:4` vertical (`front.jpg`), JPEG (`image/jpeg`), warm neutral studio ground (`#EAE8E2` / `#F7F6F3`), soft diffused natural-style editorial lighting, zero watermarks or text overlays.
- **Colourway Consistency (Priority 1)**: Preserve exact silhouette, collar, buttons, stitching, model pose/framing, and studio backdrop from the product's existing `front.jpg`, changing only the garment colourway.
- **Department Styling (Priorities 2–5)**:
  - **Clothing**: Full-silhouette studio garment or editorial model framing matching existing AUREN Clothing.
  - **Footwear**: Clean ¾ studio profile on warm travertine/neutral plinth.
  - **Rituals**: Minimalist private-label packaging (matte stone / smoked glass / matte black) on neutral stone surface.
  - **Accessories**: Crisp macro/isolated studio product photography on warm neutral surface.

## 3. Storage & Database Conventions

- **Approved RTW Secondary Colourways**: `frontend/public/images/products/<slug>/<color-slug>-front.jpg`, registered in `product_images` (`color_name = <Exact Variant Color>`, `is_primary = 0`) and mapped in `frontend/lib/media-assets.ts`.
- **Concept / Enquiry-Only SKUs**: `frontend/public/images/concepts/<slug>/front.jpg`, integrated via `product_images` (`is_primary = 1`) without altering `approval_status` or `stock_quantity`.

## 4. Full Prioritised SKU Backlog (`79` Total Assets)

### Priority 1 — Approved RTW Secondary Colourways (`12` Assets)

| Product Slug | Product Name | SKU Prefix | Photographed Colour | Missing Colourway(s) |
|---|---|---|---|---|
| `boxy-poplin-overshirt` | Boxy Poplin Overshirt | `AUR-SH-001` | Warm White | Charcoal |
| `cropped-drawstring-trouser` | Cropped Drawstring Trouser | `AUR-TR-002` | Black | Muted Grey |
| `cropped-wool-blouson` | Cropped Wool Blouson | `AUR-OW-002` | Charcoal | Oxblood |
| `double-pleated-wool-trouser` | Double Pleated Wool Trouser | `AUR-TR-001` | Charcoal | Stone |
| `fine-merino-crewneck` | Fine Merino Crewneck | `AUR-KN-001` | Charcoal | Oxblood, Stone |
| `heavyweight-jersey-tee` | Heavyweight Jersey Tee | `AUR-TS-001` | Warm White | Charcoal, Oxblood |
| `minimal-leather-belt` | Minimal Leather Belt | `AUR-AC-001` | Black | Charcoal |
| `selvedge-straight-denim` | Selvedge Straight Denim | `AUR-DN-001` | Black | Charcoal |
| `stand-collar-twill-shirt` | Stand Collar Twill Shirt | `AUR-SH-002` | Stone | Black |
| `unlined-architectural-mac` | Unlined Architectural Mac | `AUR-OW-001` | Stone | Black |

### Priority 2 — Clothing `COMING_SOON` (`13` SKUs)
- **Denim (`3`)**: `ecru-bull-denim-jean` (`AUR-DN-003`), `pleated-wide-denim-trouser` (`AUR-DN-004`), `raw-rinse-cropped-jean` (`AUR-DN-005`)
- **Knitwear (`4`)**: `cashmere-blend-polo-knit` (`AUR-KN-005`), `fine-merino-cardigan` (`AUR-KN-002`), `merino-sleeveless-vest` (`AUR-KN-004`), `ribbed-fisherman-rollneck` (`AUR-KN-003`)
- **Outerwear (`2`)**: `technical-waxed-field-jacket` (`AUR-OW-004`), `unstructured-wool-blazer` (`AUR-OW-005`)
- **Accessories (`4` Clothing-dept)**: remaining `4` Clothing-department accessories SKUs without `product_images` rows.

### Priority 3 — Footwear `COMING_SOON` (`10` SKUs)
`leather-chelsea-boot` (`AUR-FW-BOT-001`), `minimal-leather-sandal` (`AUR-FW-SND-001`), `suede-chukka-boot` (`AUR-FW-BOT-002`), `minimal-derby-shoe` (`AUR-FW-DRB-001`), `penny-loafer` (`AUR-FW-LOF-001`), `suede-driving-loafer` (`AUR-FW-LOF-002`), `leather-low-top-sneaker` (`AUR-FW-SNK-004`), `minimal-leather-sneaker` (`AUR-FW-SNK-001`), `retro-runner-sneaker` (`AUR-FW-SNK-003`), `suede-court-sneaker` (`AUR-FW-SNK-002`).

### Priority 4 — Rituals `COMING_SOON` (`14` SKUs)
- **Body Care (`4`)**: `body-moisturiser`, `body-wash`, `deodorant`, `hand-and-body-cleanser`
- **Fragrance (`4`)**: `fresh-eau-de-parfum`, `signature-eau-de-parfum`, `travel-fragrance`, `woody-eau-de-parfum`
- **Grooming Tools (`2`)**: `multi-purpose-grooming-trimmer`, `professional-hair-trimmer`
- **Hair Styling (`3`)**: `finishing-pomade`, `hair-styling-cream`, `texture-spray`
- **Skincare (`1`)**: `spf-facial-sunscreen`

### Priority 5 — Accessories `COMING_SOON` (`30` SKUs)
- **Bags & Carry (`6`)**: `compact-sling-bag`, `everyday-leather-backpack`, `minimal-crossbody-bag`, `structured-leather-tote`, `travel-organiser-pouch`, `weekender-duffel`
- **Everyday Accessories (`7`)**: `cashmere-blend-scarf`, `leather-gloves`, `merino-wool-scarf`, `minimal-tie-bar`, `premium-cotton-cap`, `reversible-leather-belt`, `sculpted-cufflinks`
- **Eyewear (`4`)**: `classic-acetate-sunglasses`, `everyday-optical-frames`, `minimal-metal-sunglasses`, `tortoiseshell-sunglasses`
- **Jewellery (`8`)**: `box-chain-necklace`, `brushed-silver-band-ring`, `figaro-chain`, `fine-curb-chain`, `link-bracelet`, `minimal-cuff-bracelet`, `minimal-signet-ring`, `sculpted-ring`
- **Leather Objects (`5`)**: `leather-cardholder`, `leather-key-organiser`, `minimal-money-clip`, `passport-holder`, `structured-bifold-wallet`

## 5. Batch Sequence & Validation Gate

1. **Batch Size**: Generate/ingest in batches of **5 assets** strictly in Priority 1 → 5 order.
2. **Per-Batch Validation**:
   - Inspect every image visually for accurate colour, silhouette, and studio consistency.
   - Verify filesystem path exists (`naturalWidth > 0`, `0` broken paths) and `product_images` row matches exact `product_id` and `color_name`.
   - Confirm `approval_status` and `stock_quantity` remain untouched.
