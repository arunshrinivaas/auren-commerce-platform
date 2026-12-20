# AUREN — Product Imagery Completion: Phase 1 Audit & Generation Manifest

**Audit Date**: 2026-12-18  
**Status**: **READ-ONLY AUDIT COMPLETE · AWAITING APPROVAL BEFORE IMAGE GENERATION**

---

## 1. Executive Summary (Live SQLite + Filesystem Audit)

- **Total Catalogue Products**: `100` (`Clothing: 35`, `Accessories: 30`, `Rituals: 20`, `Footwear: 10`, `Form: 5`)
- **Complete Multi-Image Products (`APPROVED`)**: `10` (all 10 approved RTW products have verified primary + secondary + all colourway images)
- **Products with Primary Image Only (`PARTIAL_SECONDARY_ONLY`)**: `23`
- **Products Missing Primary Images (`PENDING_PRIMARY`)**: `67`
- **Missing Secondary Images (`< 2` valid images)**: `90`
- **Broken Image References**: `0` (100% of DB `product_images.image_path` records resolve to non-empty files on disk)
- **Duplicate `image_path` Mappings**: `0`
- **Duplicate File Content Hashes (Shared Editorial Lookbook Images)**: `3`

### Attribute Representation & Shared Editorial Findings

1. **Shared Lookbook Editorial Hashes Across Approved RTW Products** (non-primary `editorial.jpg` / `angle.jpg`):
   - Hash `27d333bd22a4ab67`: `cropped-wool-blouson` (`/images/products/cropped-wool-blouson/angle.jpg`), `cropped-wool-blouson` (`/images/products/cropped-wool-blouson/editorial.jpg`), `double-pleated-wool-trouser` (`/images/products/double-pleated-wool-trouser/editorial.jpg`)
   - Hash `af9b143dd19034e5`: `selvedge-straight-denim` (`/images/products/selvedge-straight-denim/editorial.jpg`), `minimal-leather-belt` (`/images/products/minimal-leather-belt/editorial.jpg`), `heavyweight-jersey-tee` (`/images/products/heavyweight-jersey-tee/editorial.jpg`)
   - Hash `4c24512c989e733b`: `fine-merino-crewneck` (`/images/products/fine-merino-crewneck/editorial.jpg`), `boxy-poplin-overshirt` (`/images/products/boxy-poplin-overshirt/editorial.jpg`)
2. **Attribute-Representation Note**: `stand-collar-twill-shirt/front.jpg` depicts a model layering a dark zip jacket over the stone collarless shirt; while valid as an editorial look, a dedicated solo shirt front view is recommended if regenerated in a future pass.

---

## 2. Machine-Readable Manifest

Full structured JSON manifest: `docs/product-imagery-generation-manifest.json`

---

## 3. Complete 100-Product Inventory Summary

| # | Product | Primary SKU | Dept / Category | Status | Imgs | Colours | Priority | Batch | Gen Status |
|---:|---|---|---|---|---:|---|---|---|---|
| 1 | **Minimal Leather Belt** (`minimal-leather-belt`) | `AUR-AC-001-BLA-OS` | AUREN Clothing / Accessories | APPROVED | 5 | Black, Charcoal | NONE | — | `COMPLETE` |
| 2 | **Selvedge Straight Denim** (`selvedge-straight-denim`) | `AUR-DN-001-BLA-28` | AUREN Clothing / Denim | APPROVED | 5 | Black, Charcoal | NONE | — | `COMPLETE` |
| 3 | **Fine Merino Crewneck** (`fine-merino-crewneck`) | `AUR-KN-001-CHA-L` | AUREN Clothing / Knitwear | APPROVED | 6 | Charcoal, Oxblood, Stone | NONE | — | `COMPLETE` |
| 4 | **Cropped Wool Blouson** (`cropped-wool-blouson`) | `AUR-OW-002-CHA-L` | AUREN Clothing / Outerwear | APPROVED | 5 | Charcoal, Oxblood | NONE | — | `COMPLETE` |
| 5 | **Unlined Architectural Mac** (`unlined-architectural-mac`) | `AUR-OW-001-BLA-L` | AUREN Clothing / Outerwear | APPROVED | 5 | Black, Stone | NONE | — | `COMPLETE` |
| 6 | **Boxy Poplin Overshirt** (`boxy-poplin-overshirt`) | `AUR-SH-001-CHA-L` | AUREN Clothing / Shirts | APPROVED | 5 | Charcoal, Warm White | NONE | — | `COMPLETE` |
| 7 | **Stand Collar Twill Shirt** (`stand-collar-twill-shirt`) | `AUR-SH-002-BLA-L` | AUREN Clothing / Shirts | APPROVED | 4 | Black, Stone | NONE | — | `COMPLETE` |
| 8 | **Heavyweight Jersey Tee** (`heavyweight-jersey-tee`) | `AUR-TS-001-CHA-L` | AUREN Clothing / T-shirts | APPROVED | 6 | Charcoal, Oxblood, Warm White | NONE | — | `COMPLETE` |
| 9 | **Cropped Drawstring Trouser** (`cropped-drawstring-trouser`) | `AUR-TR-002-BLA-28` | AUREN Clothing / Trousers | APPROVED | 4 | Black, Muted Grey | NONE | — | `COMPLETE` |
| 10 | **Double-Pleated Wool Trouser** (`double-pleated-wool-trouser`) | `AUR-TR-001-CHA-28` | AUREN Clothing / Trousers | APPROVED | 5 | Charcoal, Stone | NONE | — | `COMPLETE` |
| 11 | **Architectural Leather Tote** (`architectural-leather-tote`) | `AUR-AC-002-BLA-OS` | AUREN Clothing / Accessories | COMING_SOON | 0 | Black, Charcoal | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 12 | **Fine Merino Scarf** (`fine-merino-scarf`) | `AUR-AC-003-CHA-OS` | AUREN Clothing / Accessories | COMING_SOON | 0 | Charcoal, Oxblood, Stone | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 13 | **Minimal Cardholder** (`minimal-cardholder`) | `AUR-AC-005-BLA-OS` | AUREN Clothing / Accessories | COMING_SOON | 0 | Black, Oxblood | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 14 | **Structured Wool Cap** (`structured-wool-cap`) | `AUR-AC-004-BLA-OS` | AUREN Clothing / Accessories | COMING_SOON | 0 | Black, Charcoal | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 15 | **Ecru Bull Denim Jean** (`ecru-bull-denim-jean`) | `AUR-DN-003-STO-28` | AUREN Clothing / Denim | COMING_SOON | 0 | Stone, Warm White | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 16 | **Pleated Wide Denim Trouser** (`pleated-wide-denim-trouser`) | `AUR-DN-004-BLA-28` | AUREN Clothing / Denim | COMING_SOON | 0 | Black, Muted Grey | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 17 | **Raw Rinse Cropped Jean** (`raw-rinse-cropped-jean`) | `AUR-DN-005-BLA-28` | AUREN Clothing / Denim | COMING_SOON | 0 | Black, Charcoal | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 18 | **Relaxed Tapered Selvedge Denim** (`relaxed-tapered-selvedge-denim`) | `AUR-DN-002-BLA-28` | AUREN Clothing / Denim | COMING_SOON | 1 | Black, Charcoal | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 19 | **Cashmere-Blend Polo Knit** (`cashmere-blend-polo-knit`) | `AUR-KN-005-BLA-L` | AUREN Clothing / Knitwear | COMING_SOON | 0 | Black, Stone | P1 | BATCH-01 | `PENDING_PRIMARY` |
| 20 | **Fine Merino Cardigan** (`fine-merino-cardigan`) | `AUR-KN-002-CHA-L` | AUREN Clothing / Knitwear | COMING_SOON | 0 | Charcoal, Stone | P1 | BATCH-02 | `PENDING_PRIMARY` |
| 21 | **Merino Sleeveless Vest** (`merino-sleeveless-vest`) | `AUR-KN-004-CHA-L` | AUREN Clothing / Knitwear | COMING_SOON | 0 | Charcoal, Oxblood | P1 | BATCH-02 | `PENDING_PRIMARY` |
| 22 | **Ribbed Fisherman Rollneck** (`ribbed-fisherman-rollneck`) | `AUR-KN-003-CHA-L` | AUREN Clothing / Knitwear | COMING_SOON | 0 | Charcoal, Warm White | P1 | BATCH-02 | `PENDING_PRIMARY` |
| 23 | **Double-Breasted Wool Overcoat** (`double-breasted-wool-overcoat`) | `AUR-OW-003-BLA-L` | AUREN Clothing / Outerwear | COMING_SOON | 1 | Black, Charcoal | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 24 | **Technical Waxed Field Jacket** (`technical-waxed-field-jacket`) | `AUR-OW-004-BLA-L` | AUREN Clothing / Outerwear | COMING_SOON | 0 | Black, Stone | P1 | BATCH-02 | `PENDING_PRIMARY` |
| 25 | **Unstructured Wool Blazer** (`unstructured-wool-blazer`) | `AUR-OW-005-CHA-L` | AUREN Clothing / Outerwear | COMING_SOON | 0 | Charcoal, Oxblood | P1 | BATCH-02 | `PENDING_PRIMARY` |
| 26 | **Brushed Flannel Work Shirt** (`brushed-flannel-work-shirt`) | `AUR-SH-004-CHA-L` | AUREN Clothing / Shirts | COMING_SOON | 1 | Charcoal, Oxblood | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 27 | **Crisp Broadcloth Dress Shirt** (`crisp-broadcloth-dress-shirt`) | `AUR-SH-003-STO-L` | AUREN Clothing / Shirts | COMING_SOON | 1 | Stone, Warm White | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 28 | **Relaxed Linen Camp Shirt** (`relaxed-linen-camp-shirt`) | `AUR-SH-005-BLA-L` | AUREN Clothing / Shirts | COMING_SOON | 1 | Black, Stone | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 29 | **Long-Sleeve Heavy Jersey Tee** (`long-sleeve-heavy-jersey-tee`) | `AUR-TS-002-CHA-L` | AUREN Clothing / T-shirts | COMING_SOON | 1 | Charcoal, Warm White | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 30 | **Mercerised Cotton Mock Neck** (`mercerised-cotton-mock-neck`) | `AUR-TS-003-BLA-L` | AUREN Clothing / T-shirts | COMING_SOON | 1 | Black, Stone | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 31 | **Pique Polo Shirt** (`pique-polo-shirt`) | `AUR-TS-004-CHA-L` | AUREN Clothing / T-shirts | COMING_SOON | 1 | Charcoal, Warm White | P4 | BATCH-10 | `PARTIAL_SECONDARY_ONLY` |
| 32 | **Relaxed Pocket Tee** (`relaxed-pocket-tee`) | `AUR-TS-005-BLA-L` | AUREN Clothing / T-shirts | COMING_SOON | 1 | Black, Muted Grey | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 33 | **Relaxed Chino Trouser** (`relaxed-chino-trouser`) | `AUR-TR-005-BLA-28` | AUREN Clothing / Trousers | COMING_SOON | 1 | Black, Stone | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 34 | **Tailored Cavalry Twill Trouser** (`tailored-cavalry-twill-trouser`) | `AUR-TR-004-BLA-28` | AUREN Clothing / Trousers | COMING_SOON | 1 | Black, Muted Grey | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 35 | **Wide-Leg Linen Trouser** (`wide-leg-linen-trouser`) | `AUR-TR-003-CHA-28` | AUREN Clothing / Trousers | COMING_SOON | 1 | Charcoal, Stone | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 36 | **Leather Chelsea Boot** (`leather-chelsea-boot`) | `AUR-FW-BOT-001-BLA-UK10` | AUREN Footwear / Boots & Sandals | COMING_SOON | 0 | Black, Espresso | P2 | BATCH-02 | `PENDING_PRIMARY` |
| 37 | **Minimal Leather Sandal** (`minimal-leather-sandal`) | `AUR-FW-SND-001-BLA-UK10` | AUREN Footwear / Boots & Sandals | COMING_SOON | 0 | Black, Espresso | P2 | BATCH-02 | `PENDING_PRIMARY` |
| 38 | **Suede Chukka Boot** (`suede-chukka-boot`) | `AUR-FW-BOT-002-CHA-UK10` | AUREN Footwear / Boots & Sandals | COMING_SOON | 0 | Charcoal, Stone | P2 | BATCH-02 | `PENDING_PRIMARY` |
| 39 | **Minimal Derby Shoe** (`minimal-derby-shoe`) | `AUR-FW-DRB-001-BLA-UK10` | AUREN Footwear / Loafers & Dress Shoes | COMING_SOON | 0 | Black, Charcoal | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 40 | **Penny Loafer** (`penny-loafer`) | `AUR-FW-LOF-001-BLA-UK10` | AUREN Footwear / Loafers & Dress Shoes | COMING_SOON | 0 | Black, Oxblood | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 41 | **Suede Driving Loafer** (`suede-driving-loafer`) | `AUR-FW-LOF-002-ESP-UK10` | AUREN Footwear / Loafers & Dress Shoes | COMING_SOON | 0 | Espresso, Stone | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 42 | **Leather Low-Top Sneaker** (`leather-low-top-sneaker`) | `AUR-FW-SNK-004-BLA-UK10` | AUREN Footwear / Sneakers | COMING_SOON | 0 | Black, Warm White | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 43 | **Minimal Leather Sneaker** (`minimal-leather-sneaker`) | `AUR-FW-SNK-001-BLA-UK10` | AUREN Footwear / Sneakers | COMING_SOON | 0 | Black, Warm White | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 44 | **Retro Runner Sneaker** (`retro-runner-sneaker`) | `AUR-FW-SNK-003-BLA-UK10` | AUREN Footwear / Sneakers | COMING_SOON | 0 | Black, Muted Grey | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 45 | **Suede Court Sneaker** (`suede-court-sneaker`) | `AUR-FW-SNK-002-CHA-UK10` | AUREN Footwear / Sneakers | COMING_SOON | 0 | Charcoal, Stone | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 46 | **Compact Sling Bag** (`compact-sling-bag`) | `AUR-ACC-BAG-005-BLA-OS` | AUREN Accessories / Bags & Carry | COMING_SOON | 0 | Black, Muted Grey | P2 | BATCH-03 | `PENDING_PRIMARY` |
| 47 | **Everyday Leather Backpack** (`everyday-leather-backpack`) | `AUR-ACC-BAG-003-BLA-OS` | AUREN Accessories / Bags & Carry | COMING_SOON | 0 | Black, Charcoal | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 48 | **Minimal Crossbody Bag** (`minimal-crossbody-bag`) | `AUR-ACC-BAG-002-BLA-OS` | AUREN Accessories / Bags & Carry | COMING_SOON | 0 | Black, Stone | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 49 | **Structured Leather Tote** (`structured-leather-tote`) | `AUR-ACC-BAG-001-BLA-OS` | AUREN Accessories / Bags & Carry | COMING_SOON | 0 | Black, Charcoal | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 50 | **Travel Organiser Pouch** (`travel-organiser-pouch`) | `AUR-ACC-BAG-006-BLA-OS` | AUREN Accessories / Bags & Carry | COMING_SOON | 0 | Black, Charcoal | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 51 | **Weekender Duffel** (`weekender-duffel`) | `AUR-ACC-BAG-004-BLA-OS` | AUREN Accessories / Bags & Carry | COMING_SOON | 0 | Black, Espresso | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 52 | **Cashmere-Blend Scarf** (`cashmere-blend-scarf`) | `AUR-ACC-EVD-003-MUT-OS` | AUREN Accessories / Everyday Accessories | COMING_SOON | 0 | Muted Grey, Oxblood | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 53 | **Leather Gloves** (`leather-gloves`) | `AUR-ACC-EVD-004-BLA-L` | AUREN Accessories / Everyday Accessories | COMING_SOON | 0 | Black, Espresso | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 54 | **Merino Wool Scarf** (`merino-wool-scarf`) | `AUR-ACC-EVD-002-CHA-OS` | AUREN Accessories / Everyday Accessories | COMING_SOON | 0 | Charcoal, Stone | P2 | BATCH-04 | `PENDING_PRIMARY` |
| 55 | **Minimal Tie Bar** (`minimal-tie-bar`) | `AUR-ACC-EVD-005-BLA-OS` | AUREN Accessories / Everyday Accessories | COMING_SOON | 0 | Black, Brushed Steel | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 56 | **Premium Cotton Cap** (`premium-cotton-cap`) | `AUR-ACC-EVD-001-BLA-OS` | AUREN Accessories / Everyday Accessories | COMING_SOON | 0 | Black, Stone | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 57 | **Reversible Leather Belt** (`reversible-leather-belt`) | `AUR-ACC-EVD-007-BLA-30` | AUREN Accessories / Everyday Accessories | COMING_SOON | 0 | Black, Espresso | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 58 | **Sculpted Cufflinks** (`sculpted-cufflinks`) | `AUR-ACC-EVD-006-STE-OS` | AUREN Accessories / Everyday Accessories | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 59 | **Classic Acetate Sunglasses** (`classic-acetate-sunglasses`) | `AUR-ACC-EYE-001-BLA-OS` | AUREN Accessories / Eyewear | COMING_SOON | 0 | Black, Charcoal | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 60 | **Everyday Optical Frames** (`everyday-optical-frames`) | `AUR-ACC-EYE-004-BLA-OS` | AUREN Accessories / Eyewear | COMING_SOON | 0 | Black, Tortoiseshell | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 61 | **Minimal Metal Sunglasses** (`minimal-metal-sunglasses`) | `AUR-ACC-EYE-003-BLA-OS` | AUREN Accessories / Eyewear | COMING_SOON | 0 | Black, Brushed Steel | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 62 | **Tortoiseshell Sunglasses** (`tortoiseshell-sunglasses`) | `AUR-ACC-EYE-002-TOR-OS` | AUREN Accessories / Eyewear | COMING_SOON | 0 | Tortoiseshell | P2 | BATCH-05 | `PENDING_PRIMARY` |
| 63 | **Box Chain Necklace** (`box-chain-necklace`) | `AUR-ACC-JWL-002-STE-50CM` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 64 | **Brushed Silver Band Ring** (`brushed-silver-band-ring`) | `AUR-ACC-JWL-005-STE-R10` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 65 | **Figaro Chain** (`figaro-chain`) | `AUR-ACC-JWL-003-STE-50CM` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 66 | **Fine Curb Chain** (`fine-curb-chain`) | `AUR-ACC-JWL-001-STE-50CM` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 67 | **Link Bracelet** (`link-bracelet`) | `AUR-ACC-JWL-008-STE-19CM` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 68 | **Minimal Cuff Bracelet** (`minimal-cuff-bracelet`) | `AUR-ACC-JWL-007-STE-ML` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 69 | **Minimal Signet Ring** (`minimal-signet-ring`) | `AUR-ACC-JWL-004-STE-R10` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 70 | **Sculpted Ring** (`sculpted-ring`) | `AUR-ACC-JWL-006-STE-R10` | AUREN Accessories / Jewellery | COMING_SOON | 0 | Sterling Silver | P2 | BATCH-06 | `PENDING_PRIMARY` |
| 71 | **Leather Cardholder** (`leather-cardholder`) | `AUR-ACC-LTH-002-BLA-OS` | AUREN Accessories / Leather Objects | COMING_SOON | 0 | Black, Oxblood | P2 | BATCH-07 | `PENDING_PRIMARY` |
| 72 | **Leather Key Organiser** (`leather-key-organiser`) | `AUR-ACC-LTH-004-BLA-OS` | AUREN Accessories / Leather Objects | COMING_SOON | 0 | Black, Espresso | P2 | BATCH-07 | `PENDING_PRIMARY` |
| 73 | **Minimal Money Clip** (`minimal-money-clip`) | `AUR-ACC-LTH-005-BLA-OS` | AUREN Accessories / Leather Objects | COMING_SOON | 0 | Black, Brushed Steel | P2 | BATCH-07 | `PENDING_PRIMARY` |
| 74 | **Passport Holder** (`passport-holder`) | `AUR-ACC-LTH-003-BLA-OS` | AUREN Accessories / Leather Objects | COMING_SOON | 0 | Black, Charcoal | P2 | BATCH-07 | `PENDING_PRIMARY` |
| 75 | **Slim Leather Wallet** (`slim-leather-wallet`) | `AUR-ACC-LTH-001-BLA-OS` | AUREN Accessories / Leather Objects | COMING_SOON | 0 | Black, Espresso | P2 | BATCH-07 | `PENDING_PRIMARY` |
| 76 | **Body Moisturiser** (`body-moisturiser`) | `AUR-RIT-BDY-002-MAT-250ML` | AUREN Rituals / Body Care | COMING_SOON | 0 | Matte Stone | P3 | BATCH-07 | `PENDING_PRIMARY` |
| 77 | **Body Wash** (`body-wash`) | `AUR-RIT-BDY-001-MAT-250ML` | AUREN Rituals / Body Care | COMING_SOON | 0 | Matte Stone | P3 | BATCH-07 | `PENDING_PRIMARY` |
| 78 | **Deodorant** (`deodorant`) | `AUR-RIT-BDY-003-MAT-75MLRO` | AUREN Rituals / Body Care | COMING_SOON | 0 | Matte Stone | P3 | BATCH-07 | `PENDING_PRIMARY` |
| 79 | **Hand and Body Cleanser** (`hand-and-body-cleanser`) | `AUR-RIT-BDY-004-MAT-300ML` | AUREN Rituals / Body Care | COMING_SOON | 0 | Matte Stone | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 80 | **Fresh Eau de Parfum** (`fresh-eau-de-parfum`) | `AUR-RIT-FRG-003-SMO-100ML` | AUREN Rituals / Fragrance | COMING_SOON | 0 | Smoked Glass | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 81 | **Signature Eau de Parfum** (`signature-eau-de-parfum`) | `AUR-RIT-FRG-001-SMO-100ML` | AUREN Rituals / Fragrance | COMING_SOON | 0 | Smoked Glass | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 82 | **Travel Fragrance** (`travel-fragrance`) | `AUR-RIT-FRG-004-SMO-10ML` | AUREN Rituals / Fragrance | COMING_SOON | 0 | Smoked Glass | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 83 | **Woody Eau de Parfum** (`woody-eau-de-parfum`) | `AUR-RIT-FRG-002-SMO-100ML` | AUREN Rituals / Fragrance | COMING_SOON | 0 | Smoked Glass | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 84 | **Multi-Purpose Grooming Trimmer** (`multi-purpose-grooming-trimmer`) | `AUR-RIT-TOL-002-MAT-PROATT` | AUREN Rituals / Grooming Tools | COMING_SOON | 0 | Matte Black | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 85 | **Precision Beard Trimmer** (`precision-beard-trimmer`) | `AUR-RIT-TOL-001-MAT-STANDA` | AUREN Rituals / Grooming Tools | COMING_SOON | 1 | Matte Black | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 86 | **Professional Hair Trimmer** (`professional-hair-trimmer`) | `AUR-RIT-TOL-003-MAT-MATTEB` | AUREN Rituals / Grooming Tools | COMING_SOON | 0 | Matte Black | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 87 | **Finishing Pomade** (`finishing-pomade`) | `AUR-RIT-HAR-004-MAT-75G` | AUREN Rituals / Hair Styling | COMING_SOON | 0 | Matte Stone | P3 | BATCH-08 | `PENDING_PRIMARY` |
| 88 | **Hair Styling Cream** (`hair-styling-cream`) | `AUR-RIT-HAR-002-MAT-100ML` | AUREN Rituals / Hair Styling | COMING_SOON | 0 | Matte Stone | P3 | BATCH-09 | `PENDING_PRIMARY` |
| 89 | **Matte Styling Clay** (`matte-styling-clay`) | `AUR-RIT-HAR-001-MAT-150G` | AUREN Rituals / Hair Styling | COMING_SOON | 1 | Matte Stone | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 90 | **Texture Spray** (`texture-spray`) | `AUR-RIT-HAR-003-MAT-150ML` | AUREN Rituals / Hair Styling | COMING_SOON | 0 | Matte Stone | P3 | BATCH-09 | `PENDING_PRIMARY` |
| 91 | **Daily Facial Cleanser** (`daily-facial-cleanser`) | `AUR-RIT-SKN-001-MAT-150ML` | AUREN Rituals / Skincare | COMING_SOON | 1 | Matte Stone | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 92 | **Exfoliating Facial Treatment** (`exfoliating-facial-treatment`) | `AUR-RIT-SKN-005-MAT-100ML` | AUREN Rituals / Skincare | COMING_SOON | 1 | Matte Stone | P4 | BATCH-11 | `PARTIAL_SECONDARY_ONLY` |
| 93 | **Facial Serum** (`facial-serum`) | `AUR-RIT-SKN-003-MAT-30ML` | AUREN Rituals / Skincare | COMING_SOON | 1 | Matte Stone | P4 | BATCH-12 | `PARTIAL_SECONDARY_ONLY` |
| 94 | **Hydrating Face Moisturiser** (`hydrating-face-moisturiser`) | `AUR-RIT-SKN-002-MAT-100ML` | AUREN Rituals / Skincare | COMING_SOON | 1 | Matte Stone | P4 | BATCH-12 | `PARTIAL_SECONDARY_ONLY` |
| 95 | **SPF Facial Sunscreen** (`spf-facial-sunscreen`) | `AUR-RIT-SKN-004-MAT-50ML` | AUREN Rituals / Skincare | COMING_SOON | 0 | Matte Stone | P3 | BATCH-09 | `PENDING_PRIMARY` |
| 96 | **Anatomical Brief** (`anatomical-brief`) | `AUR-FRM-004-BLA-L` | AUREN Form / Underwear | COMING_SOON | 1 | Black, Charcoal | P4 | BATCH-12 | `PARTIAL_SECONDARY_ONLY` |
| 97 | **Classic Woven Boxer** (`classic-woven-boxer`) | `AUR-FRM-002-STO-L` | AUREN Form / Underwear | COMING_SOON | 1 | Stone, Warm White | P4 | BATCH-12 | `PARTIAL_SECONDARY_ONLY` |
| 98 | **Everyday Trunk** (`everyday-trunk`) | `AUR-FRM-003-BLA-L` | AUREN Form / Underwear | COMING_SOON | 1 | Black, Muted Grey | P4 | BATCH-12 | `PARTIAL_SECONDARY_ONLY` |
| 99 | **Premium Boxer Brief** (`premium-boxer-brief`) | `AUR-FRM-001-BLA-L` | AUREN Form / Underwear | COMING_SOON | 1 | Black, Charcoal, Stone | P4 | BATCH-12 | `PARTIAL_SECONDARY_ONLY` |
| 100 | **Premium Cotton Undershirt** (`premium-cotton-undershirt`) | `AUR-FRM-005-BLA-L` | AUREN Form / Underwear | COMING_SOON | 1 | Black, Warm White | P4 | BATCH-12 | `PARTIAL_SECONDARY_ONLY` |

---

## 4. Generation Batches (5–10 Products per Batch) & Detailed Briefs

> **Execution Gate**: No images have been generated or overwritten. Approve specific batches before starting generation.

### BATCH-01 (8 products)

- **Architectural Leather Tote** (`architectural-leather-tote` · SKU `AUR-AC-002-BLA-OS` · ID `7d73cd58-067c-4050-a60a-24b26f269665`)
  - **Dept/Cat**: AUREN Clothing / Accessories | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Architectural Leather Tote (AUREN Clothing / Accessories). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed specification (pending supplier & lab approval): Full-grain calfskin/bridle leather [Spec PENDING APPROVAL]. Packaging direction: Cotton dust bag + rigid shipper. Design: Structured full-grain leather tote with internal zip pocket and bridle handles. Daily work & travel carryall without loud logos. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Fine Merino Scarf** (`fine-merino-scarf` · SKU `AUR-AC-003-CHA-OS` · ID `fba32841-4613-4a08-a1ec-fdc1ff57507c`)
  - **Dept/Cat**: AUREN Clothing / Accessories | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Oxblood; Secondary colourway: Stone
  - **Brief**: Fine Merino Scarf (AUREN Clothing / Accessories). Primary colourway: Charcoal (all colourways: Charcoal, Oxblood, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Brushed extra-fine merino [Dimensions & GSM PENDING APPROVAL]. Packaging direction: Rigid gift sleeve. Design: Generous brushed merino scarf with clean selvedge edges. Accessible gifting & winter layering essential. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Cardholder** (`minimal-cardholder` · SKU `AUR-AC-005-BLA-OS` · ID `d6b3888d-d6e0-41ef-aacf-0c660f5ce7c0`)
  - **Dept/Cat**: AUREN Clothing / Accessories | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Oxblood
  - **Brief**: Minimal Cardholder (AUREN Clothing / Accessories). Primary colourway: Black (all colourways: Black, Oxblood). Material/Spec: Proposed specification (pending supplier & lab approval): Vegetable-tanned calfskin [Spec PENDING APPROVAL]. Packaging direction: Rigid drawer box + cotton pouch. Design: Four-slot vegetable-tanned leather cardholder with hand-painted edges. Slim everyday pocket carry & entry-level gifting SKU. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Structured Wool Cap** (`structured-wool-cap` · SKU `AUR-AC-004-BLA-OS` · ID `69ef2b96-92a7-463b-a001-260004100843`)
  - **Dept/Cat**: AUREN Clothing / Accessories | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Structured Wool Cap (AUREN Clothing / Accessories). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed specification (pending supplier & lab approval): Wool melton & cotton sweatband [Spec PENDING APPROVAL]. Packaging direction: Recycled kraft box. Design: Six-panel melton wool cap with tonal leather strap and brushed steel clasp. Clean tonal headwear in tailored outerwear cloth. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Ecru Bull Denim Jean** (`ecru-bull-denim-jean` · SKU `AUR-DN-003-STO-28` · ID `1fd68d32-2129-4efd-9040-ba266843357f`)
  - **Dept/Cat**: AUREN Clothing / Denim | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Stone; Secondary colourway: Warm White
  - **Brief**: Ecru Bull Denim Jean (AUREN Clothing / Denim). Primary colourway: Stone (all colourways: Stone, Warm White). Material/Spec: Proposed specification (pending supplier & lab approval): Heavy cotton bull denim [oz weight PENDING APPROVAL]. Packaging direction: Recycled kraft denim wrap. Design: Straight-leg jean in architectural ecru bull denim with nickel hardware. Undyed-look warm-neutral five-pocket jean. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Pleated Wide Denim Trouser** (`pleated-wide-denim-trouser` · SKU `AUR-DN-004-BLA-28` · ID `bac10b81-b2eb-4988-8ff6-242a2da97b9e`)
  - **Dept/Cat**: AUREN Clothing / Denim | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Muted Grey
  - **Brief**: Pleated Wide Denim Trouser (AUREN Clothing / Denim). Primary colourway: Black (all colourways: Black, Muted Grey). Material/Spec: Proposed specification (pending supplier & lab approval): Midweight cotton denim [oz weight PENDING APPROVAL]. Packaging direction: Recycled kraft denim wrap. Design: Wide-leg trouser-cut denim with front pleats and slash pockets. Tailored-hybrid denim for editorial silhouettes. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Raw Rinse Cropped Jean** (`raw-rinse-cropped-jean` · SKU `AUR-DN-005-BLA-28` · ID `813d3503-f339-4633-bebe-c290e6a775cc`)
  - **Dept/Cat**: AUREN Clothing / Denim | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Raw Rinse Cropped Jean (AUREN Clothing / Denim). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed specification (pending supplier & lab approval): Raw-rinse cotton denim [oz weight PENDING APPROVAL]. Packaging direction: Recycled kraft denim wrap. Design: Five-pocket cropped straight jean with minimalist tonal hardware. Ankle-grazing straight jean for minimalist footwear pairing. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Cashmere-Blend Polo Knit** (`cashmere-blend-polo-knit` · SKU `AUR-KN-005-BLA-L` · ID `9fafa400-da31-4451-8105-8c447916642a`)
  - **Dept/Cat**: AUREN Clothing / Knitwear | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Stone
  - **Brief**: Cashmere-Blend Polo Knit (AUREN Clothing / Knitwear). Primary colourway: Black (all colourways: Black, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Cashmere/merino blend [Blend % PENDING APPROVAL]. Packaging direction: Recycled cotton dust bag. Design: Fine-gauge open-collar knit polo with ribbed hem and cuffs. Elevated open-collar knitwear for evening & travel. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-02 (8 products)

- **Fine Merino Cardigan** (`fine-merino-cardigan` · SKU `AUR-KN-002-CHA-L` · ID `e59bb0c9-9037-47df-9de7-c5670cf3a1bf`)
  - **Dept/Cat**: AUREN Clothing / Knitwear | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Stone
  - **Brief**: Fine Merino Cardigan (AUREN Clothing / Knitwear). Primary colourway: Charcoal (all colourways: Charcoal, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Extra-fine merino wool [Gauge & composition PENDING APPROVAL]. Packaging direction: Recycled kraft knitwear bag. Design: 12-gauge button-front cardigan with horn buttons and clean rib placket. Smart layering cardigan replacing casual sweatshirts. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Merino Sleeveless Vest** (`merino-sleeveless-vest` · SKU `AUR-KN-004-CHA-L` · ID `1d78748d-ab16-4d24-a2a9-90fef4949996`)
  - **Dept/Cat**: AUREN Clothing / Knitwear | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Oxblood
  - **Brief**: Merino Sleeveless Vest (AUREN Clothing / Knitwear). Primary colourway: Charcoal (all colourways: Charcoal, Oxblood). Material/Spec: Proposed specification (pending supplier & lab approval): Extra-fine merino wool [Composition PENDING APPROVAL]. Packaging direction: Recycled kraft knitwear bag. Design: Fine-knit layering vest with deep armhole and clean V-neck bind. Architectural layering vest over crisp shirting. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Ribbed Fisherman Rollneck** (`ribbed-fisherman-rollneck` · SKU `AUR-KN-003-CHA-L` · ID `3521ef17-44e5-43c8-a193-ea172f2f5ceb`)
  - **Dept/Cat**: AUREN Clothing / Knitwear | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Warm White
  - **Brief**: Ribbed Fisherman Rollneck (AUREN Clothing / Knitwear). Primary colourway: Charcoal (all colourways: Charcoal, Warm White). Material/Spec: Proposed specification (pending supplier & lab approval): 5-gauge merino or wool blend [Composition PENDING APPROVAL]. Packaging direction: Recycled cotton dust bag. Design: Heavy-gauge structured rollneck sweater with raglan sleeves. Tactile winter statement knit. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Technical Waxed Field Jacket** (`technical-waxed-field-jacket` · SKU `AUR-OW-004-BLA-L` · ID `f4230fa3-0f8e-47a4-8995-edf6f5d19b3b`)
  - **Dept/Cat**: AUREN Clothing / Outerwear | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Stone
  - **Brief**: Technical Waxed Field Jacket (AUREN Clothing / Outerwear). Primary colourway: Black (all colourways: Black, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Dry-waxed cotton or technical nylon [Composition PENDING APPROVAL]. Packaging direction: Recycled garment bag. Design: Four-pocket field jacket with concealed storm placket and dry-wax finish. All-weather utility jacket for urban commuting. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Unstructured Wool Blazer** (`unstructured-wool-blazer` · SKU `AUR-OW-005-CHA-L` · ID `d56b914e-a296-4b11-b408-f95cc8b215c4`)
  - **Dept/Cat**: AUREN Clothing / Outerwear | **Priority**: P1 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Oxblood
  - **Brief**: Unstructured Wool Blazer (AUREN Clothing / Outerwear). Primary colourway: Charcoal (all colourways: Charcoal, Oxblood). Material/Spec: Proposed specification (pending supplier & lab approval): Hopsack wool or wool-linen [Composition PENDING APPROVAL]. Packaging direction: Cotton garment bag + hanger. Design: Soft-shouldered two-button blazer with patch pockets and buggy-lined back. Effortless soft-tailored jacket pairing with tees or shirting. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Leather Chelsea Boot** (`leather-chelsea-boot` · SKU `AUR-FW-BOT-001-BLA-UK10` · ID `7cc1bb3b-332d-4b18-8a47-6ad313a256e1`)
  - **Dept/Cat**: AUREN Footwear / Boots & Sandals | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Espresso
  - **Brief**: Leather Chelsea Boot (AUREN Footwear / Boots & Sandals). Primary colourway: Black (all colourways: Black, Espresso). Material/Spec: Proposed spec: smooth calfskin upper, Goodyear/Blake-welted sole (pending supplier sign-off). Design: Wholecut-inspired Chelsea boot in smooth calfskin with tonal elastic gussets and clean ankle silhouette. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Leather Sandal** (`minimal-leather-sandal` · SKU `AUR-FW-SND-001-BLA-UK10` · ID `e7a4ce4e-a24e-49ef-84d7-65b7a0553b1d`)
  - **Dept/Cat**: AUREN Footwear / Boots & Sandals | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Espresso
  - **Brief**: Minimal Leather Sandal (AUREN Footwear / Boots & Sandals). Primary colourway: Black (all colourways: Black, Espresso). Material/Spec: Proposed spec: vegetable-tanned calfskin straps, moulded cork/EVA footbed (pending supplier sign-off). Design: Architectural double-strap slide sandal in vegetable-tanned calfskin with contoured suede-lined footbed. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Suede Chukka Boot** (`suede-chukka-boot` · SKU `AUR-FW-BOT-002-CHA-UK10` · ID `5ed5b260-4282-4918-b68a-de44a571c4ca`)
  - **Dept/Cat**: AUREN Footwear / Boots & Sandals | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Stone
  - **Brief**: Suede Chukka Boot (AUREN Footwear / Boots & Sandals). Primary colourway: Charcoal (all colourways: Charcoal, Stone). Material/Spec: Proposed spec: reverse-calf suede upper, cushioned leather insole (pending supplier sign-off). Design: Two-eyelet desert chukka boot in water-repellent suede on a natural crepe or tonal rubber sole. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-03 (8 products)

- **Minimal Derby Shoe** (`minimal-derby-shoe` · SKU `AUR-FW-DRB-001-BLA-UK10` · ID `24f355e3-0021-4de5-b5f0-5689c6829aad`)
  - **Dept/Cat**: AUREN Footwear / Loafers & Dress Shoes | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Minimal Derby Shoe (AUREN Footwear / Loafers & Dress Shoes). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed spec: full-grain calfskin, storm-welted rubber/leather sole (pending supplier sign-off). Design: Plain-toe architectural derby in matte full-grain calfskin with storm-welted profile and sleek rounded last. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Penny Loafer** (`penny-loafer` · SKU `AUR-FW-LOF-001-BLA-UK10` · ID `b26338c7-b85e-4191-909a-95a27c25a106`)
  - **Dept/Cat**: AUREN Footwear / Loafers & Dress Shoes | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Oxblood
  - **Brief**: Penny Loafer (AUREN Footwear / Loafers & Dress Shoes). Primary colourway: Black (all colourways: Black, Oxblood). Material/Spec: Proposed spec: box calfskin upper, Blake-stitched leather sole (pending supplier sign-off). Design: Unlined-feel tailored penny loafer in box calfskin with hand-stitched apron and stacked leather heel. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Suede Driving Loafer** (`suede-driving-loafer` · SKU `AUR-FW-LOF-002-ESP-UK10` · ID `00f9de07-10e6-4763-b6e1-673de8321e8a`)
  - **Dept/Cat**: AUREN Footwear / Loafers & Dress Shoes | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Espresso; Secondary colourway: Stone
  - **Brief**: Suede Driving Loafer (AUREN Footwear / Loafers & Dress Shoes). Primary colourway: Espresso (all colourways: Espresso, Stone). Material/Spec: Proposed spec: soft split suede upper, tubular moccasin construction (pending supplier sign-off). Design: Supple unlined suede moccasin driving loafer with flexible pebble rubber sole for travel and warm weather. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Leather Low-Top Sneaker** (`leather-low-top-sneaker` · SKU `AUR-FW-SNK-004-BLA-UK10` · ID `c3681465-aa30-4914-95bd-b6033841a568`)
  - **Dept/Cat**: AUREN Footwear / Sneakers | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Warm White
  - **Brief**: Leather Low-Top Sneaker (AUREN Footwear / Sneakers). Primary colourway: Black (all colourways: Black, Warm White). Material/Spec: Proposed spec: smooth nappa leather upper, calfskin lining (pending supplier sign-off). Design: Streamlined everyday low-top sneaker with minimal paneling, waxed cotton laces, and cushioned calfskin footbed. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Leather Sneaker** (`minimal-leather-sneaker` · SKU `AUR-FW-SNK-001-BLA-UK10` · ID `7d39f8b4-811c-433b-81d0-3c99e103d1af`)
  - **Dept/Cat**: AUREN Footwear / Sneakers | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Warm White
  - **Brief**: Minimal Leather Sneaker (AUREN Footwear / Sneakers). Primary colourway: Black (all colourways: Black, Warm White). Material/Spec: Proposed spec: full-grain calfskin upper, tonal stitched rubber cup sole (pending supplier sign-off). Design: Low-profile court sneaker in full-grain calfskin with tonal cup sole and clean blind-stitched quarters. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Retro Runner Sneaker** (`retro-runner-sneaker` · SKU `AUR-FW-SNK-003-BLA-UK10` · ID `f8a1aac8-016f-4b65-8f3a-ba6f07ef65d5`)
  - **Dept/Cat**: AUREN Footwear / Sneakers | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Muted Grey
  - **Brief**: Retro Runner Sneaker (AUREN Footwear / Sneakers). Primary colourway: Black (all colourways: Black, Muted Grey). Material/Spec: Proposed spec: suede and nylon upper, EVA midsole, lugged rubber outsole (pending supplier sign-off). Design: Architectural 1970s-inspired runner pairing matte suede overlays with breathable technical nylon mesh. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Suede Court Sneaker** (`suede-court-sneaker` · SKU `AUR-FW-SNK-002-CHA-UK10` · ID `114893d2-51cd-4bb5-a9e8-d718bb22b428`)
  - **Dept/Cat**: AUREN Footwear / Sneakers | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Stone
  - **Brief**: Suede Court Sneaker (AUREN Footwear / Sneakers). Primary colourway: Charcoal (all colourways: Charcoal, Stone). Material/Spec: Proposed spec: brushed suede upper, leather lining, tonal rubber cup sole (pending supplier sign-off). Design: Minimalist court silhouette in water-resistant Italian-style split suede with tonal Margom-style sole. Visual direction: 3/4 studio product shot + side profile + sole detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Compact Sling Bag** (`compact-sling-bag` · SKU `AUR-ACC-BAG-005-BLA-OS` · ID `82a31749-b0c5-4f3b-ba9e-c187a30248bb`)
  - **Dept/Cat**: AUREN Accessories / Bags & Carry | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Muted Grey
  - **Brief**: Compact Sling Bag (AUREN Accessories / Bags & Carry). Primary colourway: Black (all colourways: Black, Muted Grey). Material/Spec: Proposed spec: water-repellent Cordura-style nylon + calfskin trim (pending supplier sign-off). Design: Ergonomic technical-nylon and leather-trimmed sling bag sized for daily essentials and transit. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-04 (8 products)

- **Everyday Leather Backpack** (`everyday-leather-backpack` · SKU `AUR-ACC-BAG-003-BLA-OS` · ID `b7c65c92-f290-40eb-b451-f05d8f802aac`)
  - **Dept/Cat**: AUREN Accessories / Bags & Carry | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Everyday Leather Backpack (AUREN Accessories / Bags & Carry). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed spec: grained calfskin, padded mesh back panel (pending supplier sign-off). Design: Clean-lined commuter backpack in matte grained leather with concealed side laptop access and tonal hardware. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Crossbody Bag** (`minimal-crossbody-bag` · SKU `AUR-ACC-BAG-002-BLA-OS` · ID `83b176ce-4ab8-4da2-b98a-dc01532c4b58`)
  - **Dept/Cat**: AUREN Accessories / Bags & Carry | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Stone
  - **Brief**: Minimal Crossbody Bag (AUREN Accessories / Bags & Carry). Primary colourway: Black (all colourways: Black, Stone). Material/Spec: Proposed spec: smooth calfskin, YKK Excella zip (pending supplier sign-off). Design: Slim rectangular crossbody pouch in smooth calfskin with concealed zip closure and adjustable webbing strap. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Structured Leather Tote** (`structured-leather-tote` · SKU `AUR-ACC-BAG-001-BLA-OS` · ID `8b1aa29b-eae7-416a-9404-741dfbcb3123`)
  - **Dept/Cat**: AUREN Accessories / Bags & Carry | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Structured Leather Tote (AUREN Accessories / Bags & Carry). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed spec: full-grain calfskin, cotton twill lining (pending supplier sign-off). Design: Vertical architectural tote in full-grain pebble calfskin with padded 16-inch laptop sleeve and bridle handles. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Travel Organiser Pouch** (`travel-organiser-pouch` · SKU `AUR-ACC-BAG-006-BLA-OS` · ID `0e53f51b-5a79-48d8-b90f-3c36b0c41d43`)
  - **Dept/Cat**: AUREN Accessories / Bags & Carry | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Travel Organiser Pouch (AUREN Accessories / Bags & Carry). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed spec: coated cotton canvas, leather base & pull (pending supplier sign-off). Design: Zip-around dopp & tech organiser pouch in water-resistant coated canvas with structured leather base. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Weekender Duffel** (`weekender-duffel` · SKU `AUR-ACC-BAG-004-BLA-OS` · ID `40b31aa1-11af-48ad-976b-1ce65ef62285`)
  - **Dept/Cat**: AUREN Accessories / Bags & Carry | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Espresso
  - **Brief**: Weekender Duffel (AUREN Accessories / Bags & Carry). Primary colourway: Black (all colourways: Black, Espresso). Material/Spec: Proposed spec: full-grain leather trim, 18oz cotton canvas body (pending supplier sign-off). Design: Cabin-sized overnight duffel in full-grain leather and heavy cotton canvas with detachable shoulder strap. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Cashmere-Blend Scarf** (`cashmere-blend-scarf` · SKU `AUR-ACC-EVD-003-MUT-OS` · ID `a78acbe6-94a2-415f-a4c0-9f2d69614cd2`)
  - **Dept/Cat**: AUREN Accessories / Everyday Accessories | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Muted Grey; Secondary colourway: Oxblood
  - **Brief**: Cashmere-Blend Scarf (AUREN Accessories / Everyday Accessories). Primary colourway: Muted Grey (all colourways: Muted Grey, Oxblood). Material/Spec: Proposed spec: cashmere/merino wool blend (pending mill composition sign-off). Design: Double-faced brushed cashmere-merino scarf offering lightweight warmth in restrained neutral tones. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Leather Gloves** (`leather-gloves` · SKU `AUR-ACC-EVD-004-BLA-L` · ID `24f9af22-b593-45d8-b54b-97970c22b1d2`)
  - **Dept/Cat**: AUREN Accessories / Everyday Accessories | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Espresso
  - **Brief**: Leather Gloves (AUREN Accessories / Everyday Accessories). Primary colourway: Black (all colourways: Black, Espresso). Material/Spec: Proposed spec: lambskin leather shell, merino knit lining (pending vendor sign-off). Design: Supple lambskin dress gloves lined in fine-gauge merino knit with clean tonal wrist vent. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Merino Wool Scarf** (`merino-wool-scarf` · SKU `AUR-ACC-EVD-002-CHA-OS` · ID `69865d6f-adea-4f56-8740-fde2f4db1527`)
  - **Dept/Cat**: AUREN Accessories / Everyday Accessories | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Charcoal; Secondary colourway: Stone
  - **Brief**: Merino Wool Scarf (AUREN Accessories / Everyday Accessories). Primary colourway: Charcoal (all colourways: Charcoal, Stone). Material/Spec: Proposed spec: 100% extra-fine merino wool (pending mill sign-off). Design: Fine-woven extra-fine merino wool scarf with clean eyelash fringe and generous drape. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-05 (8 products)

- **Minimal Tie Bar** (`minimal-tie-bar` · SKU `AUR-ACC-EVD-005-BLA-OS` · ID `f0f6030b-b35e-4dbe-97c7-74fd2cca7487`)
  - **Dept/Cat**: AUREN Accessories / Everyday Accessories | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Brushed Steel
  - **Brief**: Minimal Tie Bar (AUREN Accessories / Everyday Accessories). Primary colourway: Black (all colourways: Black, Brushed Steel). Material/Spec: Proposed spec: brushed sterling silver / stainless steel (pending vendor sign-off). Design: 50mm flat architectural tie bar in brushed 925 sterling silver or PVD gunmetal steel. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Premium Cotton Cap** (`premium-cotton-cap` · SKU `AUR-ACC-EVD-001-BLA-OS` · ID `0f9c3e92-83a5-41c9-b8f1-e687ef91583e`)
  - **Dept/Cat**: AUREN Accessories / Everyday Accessories | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Stone
  - **Brief**: Premium Cotton Cap (AUREN Accessories / Everyday Accessories). Primary colourway: Black (all colourways: Black, Stone). Material/Spec: Proposed spec: 100% brushed cotton twill, leather back strap (pending vendor sign-off). Design: Unstructured six-panel cap in high-density brushed cotton twill with tonal leather strap and brushed clasp. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Reversible Leather Belt** (`reversible-leather-belt` · SKU `AUR-ACC-EVD-007-BLA-30` · ID `463239ac-8291-448a-a070-b2d4190cd697`)
  - **Dept/Cat**: AUREN Accessories / Everyday Accessories | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Espresso
  - **Brief**: Reversible Leather Belt (AUREN Accessories / Everyday Accessories). Primary colourway: Black (all colourways: Black, Espresso). Material/Spec: Proposed spec: two-tone calfskin, brushed steel pivot buckle (pending vendor sign-off). Design: 30mm reversible calfskin dress belt switching between matte black and espresso with a twist-pivot steel buckle. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Sculpted Cufflinks** (`sculpted-cufflinks` · SKU `AUR-ACC-EVD-006-STE-OS` · ID `c2731136-114f-415f-b7d6-f79be02e8766`)
  - **Dept/Cat**: AUREN Accessories / Everyday Accessories | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Sculpted Cufflinks (AUREN Accessories / Everyday Accessories). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: 925 sterling silver, brushed finish (pending vendor sign-off). Design: Geometric bar cufflinks in brushed sterling silver with T-bar swivel mechanism. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Classic Acetate Sunglasses** (`classic-acetate-sunglasses` · SKU `AUR-ACC-EYE-001-BLA-OS` · ID `4313c696-500f-40e4-9057-c7dbb3c4518a`)
  - **Dept/Cat**: AUREN Accessories / Eyewear | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Classic Acetate Sunglasses (AUREN Accessories / Eyewear). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed spec: Mazzucchelli-grade acetate, CR-39 UV400 lenses (pending optical lab sign-off). Design: Architectural square-frame sunglasses hand-finished in plant-based cellulose acetate with five-barrel hinges. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Everyday Optical Frames** (`everyday-optical-frames` · SKU `AUR-ACC-EYE-004-BLA-OS` · ID `173cb08a-04cb-4a2d-8487-186c72441199`)
  - **Dept/Cat**: AUREN Accessories / Eyewear | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Tortoiseshell
  - **Brief**: Everyday Optical Frames (AUREN Accessories / Eyewear). Primary colourway: Black (all colourways: Black, Tortoiseshell). Material/Spec: Proposed spec: cellulose acetate, 5-barrel metal hinges (pending optical lab sign-off). Design: Prescription-ready rectangular acetate optical frames with blue-light-ready demo lenses and sculpted nose pads. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Metal Sunglasses** (`minimal-metal-sunglasses` · SKU `AUR-ACC-EYE-003-BLA-OS` · ID `aeb67cbf-d205-447a-97ca-09c4ead91cf6`)
  - **Dept/Cat**: AUREN Accessories / Eyewear | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Brushed Steel
  - **Brief**: Minimal Metal Sunglasses (AUREN Accessories / Eyewear). Primary colourway: Black (all colourways: Black, Brushed Steel). Material/Spec: Proposed spec: brushed stainless/titanium alloy, UV400 lenses (pending optical lab sign-off). Design: Lightweight titanium-feel wire-frame sunglasses with subtle geometric bridge and anti-reflective lenses. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Tortoiseshell Sunglasses** (`tortoiseshell-sunglasses` · SKU `AUR-ACC-EYE-002-TOR-OS` · ID `afc16f7d-269f-4530-adca-0b22b493fe8c`)
  - **Dept/Cat**: AUREN Accessories / Eyewear | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Tortoiseshell Sunglasses (AUREN Accessories / Eyewear). Primary colourway: Tortoiseshell (all colourways: Tortoiseshell). Material/Spec: Proposed spec: cellulose acetate frame, CR-39 UV400 polarised option (pending optical lab sign-off). Design: Keyhole-bridge rounded sunglasses in warm dark tortoiseshell acetate with tonal green-grey UV400 lenses. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-06 (8 products)

- **Box Chain Necklace** (`box-chain-necklace` · SKU `AUR-ACC-JWL-002-STE-50CM` · ID `610a008c-1421-4311-a701-2dbc56b03155`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Box Chain Necklace (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: 925 sterling silver, lobster clasp (pending assay & vendor sign-off). Design: Architectural 2.5mm square-link Venetian box chain necklace engineered to sit flat against knitwear or shirting. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Brushed Silver Band Ring** (`brushed-silver-band-ring` · SKU `AUR-ACC-JWL-005-STE-R10` · ID `d2c5adc7-ea8b-416c-87cb-3ccc4e378308`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Brushed Silver Band Ring (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: solid 925 sterling silver, 4mm width (pending assay sign-off). Design: 4mm flat-profile architectural band ring with fine circumferential brushed texture. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Figaro Chain** (`figaro-chain` · SKU `AUR-ACC-JWL-003-STE-50CM` · ID `33c0fa76-a360-4453-9706-3a22801b133a`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Figaro Chain (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: 925 sterling silver, brushed finish (pending assay & vendor sign-off). Design: Classic alternating-link Figaro chain in brushed sterling silver with minimal 3:1 rhythm. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Fine Curb Chain** (`fine-curb-chain` · SKU `AUR-ACC-JWL-001-STE-50CM` · ID `bc3d86c6-dff2-4c51-a716-a02233c0e18c`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Fine Curb Chain (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: 925 sterling silver, rhodium/anti-tarnish finish (pending assay & vendor sign-off). Design: Understated 3mm flat-cut curb chain necklace in recycled 925 sterling silver with custom box clasp. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Link Bracelet** (`link-bracelet` · SKU `AUR-ACC-JWL-008-STE-19CM` · ID `01208a23-4128-42d0-904a-3a03e7cdad06`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Link Bracelet (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: 925 sterling silver, integrated box clasp (pending assay sign-off). Design: Medium-weight rectangular link bracelet in 925 sterling silver with integrated concealed clasp. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Cuff Bracelet** (`minimal-cuff-bracelet` · SKU `AUR-ACC-JWL-007-STE-ML` · ID `2a628087-921c-467e-b28b-7e0e1d1b2e71`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Minimal Cuff Bracelet (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: solid 925 sterling silver, malleable open cuff (pending assay sign-off). Design: Open architectural torque cuff bracelet in brushed 925 sterling silver with chamfered ends. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Signet Ring** (`minimal-signet-ring` · SKU `AUR-ACC-JWL-004-STE-R10` · ID `41e69874-b0f8-4d32-b43d-9a26d8f72152`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Minimal Signet Ring (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: solid 925 sterling silver, comfort-fit inner band (pending assay sign-off). Design: Clean oval-bezel signet ring in solid 925 sterling silver with softly brushed satin top face. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Sculpted Ring** (`sculpted-ring` · SKU `AUR-ACC-JWL-006-STE-R10` · ID `4cb5e977-18c9-4301-863e-b656ad1d43b6`)
  - **Dept/Cat**: AUREN Accessories / Jewellery | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Sculpted Ring (AUREN Accessories / Jewellery). Primary colourway: Sterling Silver (all colourways: Sterling Silver). Material/Spec: Proposed spec: solid 925 sterling silver, lost-wax cast (pending assay sign-off). Design: Organic-architectural tapered band ring cast in solid sterling silver with polished inner bevel. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-07 (8 products)

- **Leather Cardholder** (`leather-cardholder` · SKU `AUR-ACC-LTH-002-BLA-OS` · ID `33d19736-f95e-448c-815a-e54cda081d97`)
  - **Dept/Cat**: AUREN Accessories / Leather Objects | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Oxblood
  - **Brief**: Leather Cardholder (AUREN Accessories / Leather Objects). Primary colourway: Black (all colourways: Black, Oxblood). Material/Spec: Proposed spec: grained calfskin, tonal edge paint (pending vendor sign-off). Design: Five-pocket everyday cardholder in fine-grain calfskin with central folded-note compartment. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Leather Key Organiser** (`leather-key-organiser` · SKU `AUR-ACC-LTH-004-BLA-OS` · ID `10edc0a0-f79d-4b6c-8e60-6b1ec5550997`)
  - **Dept/Cat**: AUREN Accessories / Leather Objects | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Espresso
  - **Brief**: Leather Key Organiser (AUREN Accessories / Leather Objects). Primary colourway: Black (all colourways: Black, Espresso). Material/Spec: Proposed spec: vegetable-tanned leather + stainless steel screw post (pending vendor sign-off). Design: Silent wrap-around key organiser holding up to six keys in vegetable-tanned leather with brushed steel post. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Minimal Money Clip** (`minimal-money-clip` · SKU `AUR-ACC-LTH-005-BLA-OS` · ID `2280bfe1-e72c-4b0b-a246-69de414ff21d`)
  - **Dept/Cat**: AUREN Accessories / Leather Objects | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Brushed Steel
  - **Brief**: Minimal Money Clip (AUREN Accessories / Leather Objects). Primary colourway: Black (all colourways: Black, Brushed Steel). Material/Spec: Proposed spec: 316L brushed steel + calfskin sleeve (pending vendor sign-off). Design: Brushed stainless steel tension money clip wrapped in a slim calfskin grip. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Passport Holder** (`passport-holder` · SKU `AUR-ACC-LTH-003-BLA-OS` · ID `953c9c22-53be-4aff-af9a-08f9f4ec8eeb`)
  - **Dept/Cat**: AUREN Accessories / Leather Objects | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Charcoal
  - **Brief**: Passport Holder (AUREN Accessories / Leather Objects). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed spec: full-grain calfskin, microsuede lining (pending vendor sign-off). Design: Travel passport sleeve in supple calfskin with two boarding-pass and card slots. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Slim Leather Wallet** (`slim-leather-wallet` · SKU `AUR-ACC-LTH-001-BLA-OS` · ID `ca3bfa2b-d86b-428f-89e7-5f5dba8717c4`)
  - **Dept/Cat**: AUREN Accessories / Leather Objects | **Priority**: P2 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary colourway: Black; Secondary colourway: Espresso
  - **Brief**: Slim Leather Wallet (AUREN Accessories / Leather Objects). Primary colourway: Black (all colourways: Black, Espresso). Material/Spec: Proposed spec: 1.0mm vegetable-tanned calfskin, hand-painted edges (pending vendor sign-off). Design: Six-slot bifold wallet in vegetable-tanned full-grain calfskin with skived edges for minimal pocket bulk. Visual direction: Macro studio tabletop still life on warm travertine/stone; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Body Moisturiser** (`body-moisturiser` · SKU `AUR-RIT-BDY-002-MAT-250ML` · ID `028d3495-24c3-446c-b228-20d660360dd9`)
  - **Dept/Cat**: AUREN Rituals / Body Care | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Body Moisturiser (AUREN Rituals / Body Care). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Fast-absorbing botanical/shea emulsion [INCI PENDING LAB]. Packaging direction: 250ml matte PCR pump bottle. Design: Lightweight nourishing body lotion designed for immediate dressing after application. Fast-absorbing daily body lotion with dry-touch finish. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Body Wash** (`body-wash` · SKU `AUR-RIT-BDY-001-MAT-250ML` · ID `d5ac03d8-6286-414f-9da6-e542f27041a6`)
  - **Dept/Cat**: AUREN Rituals / Body Care | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Body Wash (AUREN Rituals / Body Care). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Sulfate-free body cleanser [INCI & scent PENDING LAB]. Packaging direction: 500ml matte PCR pump bottle. Design: Low-lather conditioning body wash that cleanses without drying. Elevated daily shower staple with subtle woody-aromatic scent. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Deodorant** (`deodorant` · SKU `AUR-RIT-BDY-003-MAT-75MLRO` · ID `03374120-0ba6-4387-a9ba-846f598bd788`)
  - **Dept/Cat**: AUREN Rituals / Body Care | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Deodorant (AUREN Rituals / Body Care). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Aluminium-free or gentle odour-neutralising base [INCI PENDING LAB]. Packaging direction: Matte refillable-style stick or roll-on tube. Design: Gentle everyday deodorant formulated to minimise white marks on dark knitwear. Clean all-day odour protection without staining shirts. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-08 (8 products)

- **Hand and Body Cleanser** (`hand-and-body-cleanser` · SKU `AUR-RIT-BDY-004-MAT-300ML` · ID `385f9639-77ce-49f9-acec-fecfdad9153d`)
  - **Dept/Cat**: AUREN Rituals / Body Care | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Hand and Body Cleanser (AUREN Rituals / Body Care). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Mild botanical surfactant blend [INCI PENDING LAB]. Packaging direction: 300ml amber/stone pump + 500ml recyclable refill pouch. Design: Aromatic gentle hand & body wash crafted for frequent daily use. Architectural sink-side staple & refillable home ritual. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Fresh Eau de Parfum** (`fresh-eau-de-parfum` · SKU `AUR-RIT-FRG-003-SMO-100ML` · ID `ca768b94-bbfd-454f-b3c8-312797646214`)
  - **Dept/Cat**: AUREN Rituals / Fragrance | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Fresh Eau de Parfum (AUREN Rituals / Fragrance). Primary colourway: Smoked Glass (all colourways: Smoked Glass). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Fresh citrus-aromatic EDP [IFRA formula & notes PENDING PERFUMER]. Packaging direction: Frosted clear glass flacon + magnetic cap + rigid box. Design: Clean aromatic Eau de Parfum with bergamot, neroli, and mineral musk. Crisp daytime citrus-mineral signature. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Signature Eau de Parfum** (`signature-eau-de-parfum` · SKU `AUR-RIT-FRG-001-SMO-100ML` · ID `a1d6571e-639f-4515-8029-633a84db6011`)
  - **Dept/Cat**: AUREN Rituals / Fragrance | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Signature Eau de Parfum (AUREN Rituals / Fragrance). Primary colourway: Smoked Glass (all colourways: Smoked Glass). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Fine fragrance EDP concentration [IFRA formula & notes PENDING PERFUMER]. Packaging direction: Heavy flint glass flacon + magnetic matte cap + rigid box. Design: AUREN's signature Eau de Parfum balancing dry woods, mineral spice, and warmth. House signature scent — architectural, dry, memorable. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Travel Fragrance** (`travel-fragrance` · SKU `AUR-RIT-FRG-004-SMO-10ML` · ID `7ad9bad0-050a-4ccd-91d7-5864c6479f65`)
  - **Dept/Cat**: AUREN Rituals / Fragrance | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Travel Fragrance (AUREN Rituals / Fragrance). Primary colourway: Smoked Glass (all colourways: Smoked Glass). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: EDP travel vials [IFRA formula PENDING PERFUMER]. Packaging direction: Anodized refillable/sleek vial + slim rigid sleeve. Design: Pocket-sized Eau de Parfum atomiser engineered for carry-on travel. Accessible discovery & cabin-ready atomiser. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Woody Eau de Parfum** (`woody-eau-de-parfum` · SKU `AUR-RIT-FRG-002-SMO-100ML` · ID `22d6ba13-f83b-40c9-a570-e372f4c16c01`)
  - **Dept/Cat**: AUREN Rituals / Fragrance | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Woody Eau de Parfum (AUREN Rituals / Fragrance). Primary colourway: Smoked Glass (all colourways: Smoked Glass). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Woody EDP [IFRA formula & notes PENDING PERFUMER]. Packaging direction: Smoked glass flacon + magnetic matte cap + rigid box. Design: Resinous woody Eau de Parfum built around cedar, vetiver, and dry amber. Evening & autumn/winter cedar-vetiver study. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Multi-Purpose Grooming Trimmer** (`multi-purpose-grooming-trimmer` · SKU `AUR-RIT-TOL-002-MAT-PROATT` · ID `03c7608e-aa61-4e1d-9f23-88bc1789fc48`)
  - **Dept/Cat**: AUREN Rituals / Grooming Tools | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Multi-Purpose Grooming Trimmer (AUREN Rituals / Grooming Tools). Primary colourway: Matte Black (all colourways: Matte Black). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Waterproof (IPX target) multi-head trimmer [Specs PENDING OEM]. Packaging direction: Rigid drawer box + travel pouch. Design: Modular cordless trimmer with beard, body, and detail attachments. All-in-one waterproof travel & home grooming system. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Professional Hair Trimmer** (`professional-hair-trimmer` · SKU `AUR-RIT-TOL-003-MAT-MATTEB` · ID `a621112d-ffda-48e6-89bf-fcf74bb26230`)
  - **Dept/Cat**: AUREN Rituals / Grooming Tools | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Professional Hair Trimmer (AUREN Rituals / Grooming Tools). Primary colourway: Matte Black (all colourways: Matte Black). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: High-torque rotary/linear motor, T-blade [RPM & runtime PENDING OEM]. Packaging direction: Rigid presentation box + charging dock. Design: Balanced cordless hair trimmer with zero-gap-ready precision blade. High-torque T-blade trimmer for crisp necklines & fades. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Finishing Pomade** (`finishing-pomade` · SKU `AUR-RIT-HAR-004-MAT-75G` · ID `de60f114-7e9d-48d0-955b-84b08d214c13`)
  - **Dept/Cat**: AUREN Rituals / Hair Styling | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Finishing Pomade (AUREN Rituals / Hair Styling). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Water-based low-sheen pomade [INCI PENDING LAB]. Packaging direction: Heavy-wall matte jar + aluminium lid. Design: Water-soluble pomade offering controlled hold and effortless rinse-out. Clean low-sheen pomade for classic combed silhouettes. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-09 (3 products)

- **Hair Styling Cream** (`hair-styling-cream` · SKU `AUR-RIT-HAR-002-MAT-100ML` · ID `4300de78-2d00-488c-a1a9-a71fc3d29d28`)
  - **Dept/Cat**: AUREN Rituals / Hair Styling | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Hair Styling Cream (AUREN Rituals / Hair Styling). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Light emulsion styling cream [INCI PENDING LAB]. Packaging direction: Matte squeeze tube or pump bottle + carton. Design: Conditioning styling cream for soft definition and natural movement. Weightless control for medium-to-longer hair. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Texture Spray** (`texture-spray` · SKU `AUR-RIT-HAR-003-MAT-150ML` · ID `3fb58120-a2e9-4b9a-a05e-8218c0297628`)
  - **Dept/Cat**: AUREN Rituals / Hair Styling | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: Texture Spray (AUREN Rituals / Hair Styling). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Sea-salt/polymer mist without drying alcohol [INCI PENDING LAB]. Packaging direction: Matte aluminium or PCR spray bottle. Design: Fine-mist non-aerosol texture spray for natural separation and lift. Effortless volume & matte grip pre-styler. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **SPF Facial Sunscreen** (`spf-facial-sunscreen` · SKU `AUR-RIT-SKN-004-MAT-50ML` · ID `3c670f64-8b79-481c-8f64-6e35e280c2ba`)
  - **Dept/Cat**: AUREN Rituals / Skincare | **Priority**: P3 | **Current Images**: 0
  - **Missing**: Primary front image; Secondary angle/detail view
  - **Brief**: SPF Facial Sunscreen (AUREN Rituals / Skincare). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Broad-spectrum SPF 50 PA++++ fluid [UV filters & INCI PENDING LAB]. Packaging direction: Slim matte squeeze tube with precision nozzle + carton. Design: Fluid broad-spectrum facial sunscreen with dry-touch invisible finish. Zero-white-cast daily UV protection. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-10 (8 products)

- **Relaxed Tapered Selvedge Denim** (`relaxed-tapered-selvedge-denim` · SKU `AUR-DN-002-BLA-28` · ID `ca37f692-b9f8-4877-b583-3b0c6ab1c278`)
  - **Dept/Cat**: AUREN Clothing / Denim | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Charcoal; Secondary angle/detail view
  - **Brief**: Relaxed Tapered Selvedge Denim (AUREN Clothing / Denim). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed specification (pending supplier & lab approval): Selvedge cotton denim [oz weight PENDING APPROVAL]. Packaging direction: Recycled kraft denim wrap. Design: Roomy thigh tapering cleanly to ankle in unwashed-look selvedge. Contemporary athletic-fit selvedge jean. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Double-Breasted Wool Overcoat** (`double-breasted-wool-overcoat` · SKU `AUR-OW-003-BLA-L` · ID `7873cb16-f941-43c2-a290-a885bc6b5577`)
  - **Dept/Cat**: AUREN Clothing / Outerwear | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Charcoal; Secondary angle/detail view
  - **Brief**: Double-Breasted Wool Overcoat (AUREN Clothing / Outerwear). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed specification (pending supplier & lab approval): Heavyweight wool melton & cupro lining [Composition PENDING APPROVAL]. Packaging direction: Full-length cotton garment bag + cedar hanger. Design: Full-length architectural overcoat with peak lapel and horn buttons. Hero winter coat anchored at accessible luxury pricing. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Brushed Flannel Work Shirt** (`brushed-flannel-work-shirt` · SKU `AUR-SH-004-CHA-L` · ID `13843bc4-edc7-4a62-9b5f-7500a830fd51`)
  - **Dept/Cat**: AUREN Clothing / Shirts | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Charcoal; Secondary colourway: Oxblood; Secondary angle/detail view
  - **Brief**: Brushed Flannel Work Shirt (AUREN Clothing / Shirts). Primary colourway: Charcoal (all colourways: Charcoal, Oxblood). Material/Spec: Proposed specification (pending supplier & lab approval): Double-brushed cotton twill [GSM & composition PENDING APPROVAL]. Packaging direction: Recycled kraft garment bag + tissue. Design: Double-brushed cotton twill shirt with twin mitred chest pockets and corozo buttons. Textured cold-weather overshirt for weekend & casual layering. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Crisp Broadcloth Dress Shirt** (`crisp-broadcloth-dress-shirt` · SKU `AUR-SH-003-STO-L` · ID `ef7516fd-6ca5-4005-8cda-ed55750fb657`)
  - **Dept/Cat**: AUREN Clothing / Shirts | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Stone; Secondary colourway: Warm White; Secondary angle/detail view
  - **Brief**: Crisp Broadcloth Dress Shirt (AUREN Clothing / Shirts). Primary colourway: Stone (all colourways: Stone, Warm White). Material/Spec: Proposed specification (pending supplier & lab approval): Long-staple cotton broadcloth [GSM & weave PENDING APPROVAL]. Packaging direction: Folded with recycled board + cotton dust bag. Design: Concealed-placket formal shirt with French seams and clean collar stand. Refined everyday formal shirt for tailored office & evening wear. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Relaxed Linen Camp Shirt** (`relaxed-linen-camp-shirt` · SKU `AUR-SH-005-BLA-L` · ID `07511814-521f-4ff2-9f3d-2df5160b19c6`)
  - **Dept/Cat**: AUREN Clothing / Shirts | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Stone; Secondary angle/detail view
  - **Brief**: Relaxed Linen Camp Shirt (AUREN Clothing / Shirts). Primary colourway: Black (all colourways: Black, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): European flax linen [GSM & composition PENDING APPROVAL]. Packaging direction: Recycled kraft garment bag + tissue. Design: Open-collar camp shirt with straight hem, side vents, and relaxed drape. Breathable warm-weather resort & city shirt. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Long-Sleeve Heavy Jersey Tee** (`long-sleeve-heavy-jersey-tee` · SKU `AUR-TS-002-CHA-L` · ID `0f0e5663-88a7-40e8-b398-b991bb8f6e0f`)
  - **Dept/Cat**: AUREN Clothing / T-shirts | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Charcoal; Secondary colourway: Warm White; Secondary angle/detail view
  - **Brief**: Long-Sleeve Heavy Jersey Tee (AUREN Clothing / T-shirts). Primary colourway: Charcoal (all colourways: Charcoal, Warm White). Material/Spec: Proposed specification (pending supplier & lab approval): Heavy combed cotton jersey [GSM PENDING APPROVAL]. Packaging direction: Compostable frosted poly + AUREN seal. Design: Structured long-sleeve tee with rib cuffs and dropped shoulder. Transitional heavyweight long-sleeve layer. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Mercerised Cotton Mock Neck** (`mercerised-cotton-mock-neck` · SKU `AUR-TS-003-BLA-L` · ID `50c2dc00-a805-4bf5-b9c3-5694745c7d67`)
  - **Dept/Cat**: AUREN Clothing / T-shirts | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Stone; Secondary angle/detail view
  - **Brief**: Mercerised Cotton Mock Neck (AUREN Clothing / T-shirts). Primary colourway: Black (all colourways: Black, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Mercerised cotton interlock [GSM PENDING APPROVAL]. Packaging direction: Compostable frosted poly + AUREN seal. Design: Smooth interlock mock-neck tee engineered to sit cleanly under outerwear. Elevated under-blazer knit tee for minimalist tailoring. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Pique Polo Shirt** (`pique-polo-shirt` · SKU `AUR-TS-004-CHA-L` · ID `c61b61c5-ad96-40c6-bd33-e32deb5b6af9`)
  - **Dept/Cat**: AUREN Clothing / T-shirts | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Charcoal; Secondary colourway: Warm White; Secondary angle/detail view
  - **Brief**: Pique Polo Shirt (AUREN Clothing / T-shirts). Primary colourway: Charcoal (all colourways: Charcoal, Warm White). Material/Spec: Proposed specification (pending supplier & lab approval): Dry-hand cotton piqué [GSM PENDING APPROVAL]. Packaging direction: Recycled kraft bag + tissue. Design: Two-button architectural polo in dry-hand cotton piqué with tonal collar. Clean smart-casual polo without loud branding. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-11 (8 products)

- **Relaxed Pocket Tee** (`relaxed-pocket-tee` · SKU `AUR-TS-005-BLA-L` · ID `75dfe350-1278-4f1b-9504-9f7f3d8b27e2`)
  - **Dept/Cat**: AUREN Clothing / T-shirts | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Muted Grey; Secondary angle/detail view
  - **Brief**: Relaxed Pocket Tee (AUREN Clothing / T-shirts). Primary colourway: Black (all colourways: Black, Muted Grey). Material/Spec: Proposed specification (pending supplier & lab approval): Combed cotton jersey [GSM PENDING APPROVAL]. Packaging direction: Compostable frosted poly + AUREN seal. Design: Relaxed-fit tee with single mitred chest pocket and bound neckline. Everyday relaxed tee with subtle utility detail. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Relaxed Chino Trouser** (`relaxed-chino-trouser` · SKU `AUR-TR-005-BLA-28` · ID `bf92c1df-764f-45e2-8101-7752355cdaa3`)
  - **Dept/Cat**: AUREN Clothing / Trousers | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Stone; Secondary angle/detail view
  - **Brief**: Relaxed Chino Trouser (AUREN Clothing / Trousers). Primary colourway: Black (all colourways: Black, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Compact cotton twill [GSM PENDING APPROVAL]. Packaging direction: Recycled kraft garment bag. Design: Garment-washed compact twill chino with welt pockets and straight leg. Accessible everyday chino bridging work and weekend. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Tailored Cavalry Twill Trouser** (`tailored-cavalry-twill-trouser` · SKU `AUR-TR-004-BLA-28` · ID `bf59a135-65b3-476b-bcb8-dc593683b331`)
  - **Dept/Cat**: AUREN Clothing / Trousers | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Muted Grey; Secondary angle/detail view
  - **Brief**: Tailored Cavalry Twill Trouser (AUREN Clothing / Trousers). Primary colourway: Black (all colourways: Black, Muted Grey). Material/Spec: Proposed specification (pending supplier & lab approval): High-twist wool/cotton cavalry twill [Composition PENDING APPROVAL]. Packaging direction: Breathable garment cover. Design: High-twist cavalry twill trouser with extended waistband tab. Structured year-round dress trouser with sharp crease. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Wide-Leg Linen Trouser** (`wide-leg-linen-trouser` · SKU `AUR-TR-003-CHA-28` · ID `f2eac223-da91-4244-8b6f-872f8336cf3e`)
  - **Dept/Cat**: AUREN Clothing / Trousers | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Charcoal; Secondary colourway: Stone; Secondary angle/detail view
  - **Brief**: Wide-Leg Linen Trouser (AUREN Clothing / Trousers). Primary colourway: Charcoal (all colourways: Charcoal, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Heavyweight linen or linen-cotton [Composition PENDING APPROVAL]. Packaging direction: Recycled kraft garment bag. Design: Full-cut trouser with deep single pleats and side waist adjusters. Relaxed warm-weather tailored trouser. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Precision Beard Trimmer** (`precision-beard-trimmer` · SKU `AUR-RIT-TOL-001-MAT-STANDA` · ID `233ca92c-4a11-4e52-8141-403cac55dd21`)
  - **Dept/Cat**: AUREN Rituals / Grooming Tools | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary angle/detail view
  - **Brief**: Precision Beard Trimmer (AUREN Rituals / Grooming Tools). Primary colourway: Matte Black (all colourways: Matte Black). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Matte aluminium/ABS body, USB-C, stainless/titanium blade [Specs PENDING OEM]. Packaging direction: Architectural rigid foam-insert box + braided USB-C cable. Design: Quiet precision trimmer engineered for clean stubble and cheek-line detailing. Minimalist anodized-finish everyday beard trimmer. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Matte Styling Clay** (`matte-styling-clay` · SKU `AUR-RIT-HAR-001-MAT-150G` · ID `062448a5-503f-42f8-b3bd-233aef638bc4`)
  - **Dept/Cat**: AUREN Rituals / Hair Styling | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary angle/detail view
  - **Brief**: Matte Styling Clay (AUREN Rituals / Hair Styling). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Kaolin/bentonite clay & natural wax base [INCI PENDING LAB]. Packaging direction: Heavy-wall matte charcoal jar + minimalist aluminium lid. Design: Reworkable matte clay delivering pliable structure without stiffness. Hero daily styling clay with natural zero-shine hold. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Daily Facial Cleanser** (`daily-facial-cleanser` · SKU `AUR-RIT-SKN-001-MAT-150ML` · ID `d57b0b77-394f-4db5-aebf-494c3a49f47e`)
  - **Dept/Cat**: AUREN Rituals / Skincare | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary angle/detail view
  - **Brief**: Daily Facial Cleanser (AUREN Rituals / Skincare). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Sulfate-free gentle surfactant base [INCI & pH PENDING LAB/APPROVAL]. Packaging direction: Matte stone-tinted PCR pump bottle + minimalist carton. Design: Gentle pH-balanced daily cleanser formulated to remove urban grime without stripping. Foundational low-foam daily cleanser for all skin types. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Exfoliating Facial Treatment** (`exfoliating-facial-treatment` · SKU `AUR-RIT-SKN-005-MAT-100ML` · ID `e6a9aed0-d175-45d0-ab98-8ba59183af77`)
  - **Dept/Cat**: AUREN Rituals / Skincare | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary angle/detail view
  - **Brief**: Exfoliating Facial Treatment (AUREN Rituals / Skincare). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Mild AHA/BHA or enzyme solution [Acid % & pH PENDING LAB]. Packaging direction: Smoked glass bottle + carton with usage leaflet. Design: Controlled leave-on/rinse-off exfoliating treatment to refine pores. Weekly resurfacing solution for texture & ingrown prevention. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.

### BATCH-12 (7 products)

- **Facial Serum** (`facial-serum` · SKU `AUR-RIT-SKN-003-MAT-30ML` · ID `c575964f-2933-4544-aad1-3bc807f99faa`)
  - **Dept/Cat**: AUREN Rituals / Skincare | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary angle/detail view
  - **Brief**: Facial Serum (AUREN Rituals / Skincare). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Water-based niacinamide/peptide serum [Exact % & INCI PENDING LAB]. Packaging direction: Amber/smoked glass dropper bottle + rigid carton. Design: Concentrated daily serum designed for tone clarity and post-shave calm. Targeted brightening & barrier-calming treatment. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Hydrating Face Moisturiser** (`hydrating-face-moisturiser` · SKU `AUR-RIT-SKN-002-MAT-100ML` · ID `576a144a-59e5-48e6-a5a6-03fb32c628f0`)
  - **Dept/Cat**: AUREN Rituals / Skincare | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary angle/detail view
  - **Brief**: Hydrating Face Moisturiser (AUREN Rituals / Skincare). Primary colourway: Matte Stone (all colourways: Matte Stone). Material/Spec: Proposed specification (pending supplier & lab approval): OEM Brief: Lightweight humectant/ceramide emulsion [INCI PENDING LAB/APPROVAL]. Packaging direction: Airless matte pump or frosted glass jar + carton. Design: Fast-absorbing daily moisturiser engineered for non-greasy barrier support. Lightweight matte-finish daily hydration for men's skin. Visual direction: Minimalist matte apothecary bottle/vessel studio still life; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Anatomical Brief** (`anatomical-brief` · SKU `AUR-FRM-004-BLA-L` · ID `c5699705-d0b7-4849-af7e-a58aea1b5b1d`)
  - **Dept/Cat**: AUREN Form / Underwear | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Charcoal; Secondary angle/detail view
  - **Brief**: Anatomical Brief (AUREN Form / Underwear). Primary colourway: Black (all colourways: Black, Charcoal). Material/Spec: Proposed specification (pending supplier & lab approval): Stretch modal/cotton jersey [Composition PENDING APPROVAL]. Packaging direction: Matte minimal rigid box. Design: Articulated front-pouch brief with minimal bulk and soft leg bind. Sculpted minimalist brief for clean under-trouser lines. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Classic Woven Boxer** (`classic-woven-boxer` · SKU `AUR-FRM-002-STO-L` · ID `2f87e2fa-d484-4f4d-9c5b-6fddeb760175`)
  - **Dept/Cat**: AUREN Form / Underwear | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Stone; Secondary colourway: Warm White; Secondary angle/detail view
  - **Brief**: Classic Woven Boxer (AUREN Form / Underwear). Primary colourway: Stone (all colourways: Stone, Warm White). Material/Spec: Proposed specification (pending supplier & lab approval): Compact cotton poplin [GSM & composition PENDING APPROVAL]. Packaging direction: Matte minimal rigid box. Design: Tailored relaxed woven boxer with concealed button fly and side vents. Breathable relaxed woven boxer in shirting-grade poplin. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Everyday Trunk** (`everyday-trunk` · SKU `AUR-FRM-003-BLA-L` · ID `acae58e6-4bdf-45f8-8f61-9566c57581c7`)
  - **Dept/Cat**: AUREN Form / Underwear | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Muted Grey; Secondary angle/detail view
  - **Brief**: Everyday Trunk (AUREN Form / Underwear). Primary colourway: Black (all colourways: Black, Muted Grey). Material/Spec: Proposed specification (pending supplier & lab approval): Combed cotton/elastane or modal [Composition PENDING APPROVAL]. Packaging direction: Matte minimal rigid box. Design: Supportive short-leg trunk with zero-roll soft-touch elastic waistband. Shorter-inseam athletic trunk for tailored trouser fit. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Premium Boxer Brief** (`premium-boxer-brief` · SKU `AUR-FRM-001-BLA-L` · ID `f4c531e6-d96d-4e72-bf15-18a1d3b85231`)
  - **Dept/Cat**: AUREN Form / Underwear | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Charcoal; Secondary colourway: Stone; Secondary angle/detail view
  - **Brief**: Premium Boxer Brief (AUREN Form / Underwear). Primary colourway: Black (all colourways: Black, Charcoal, Stone). Material/Spec: Proposed specification (pending supplier & lab approval): Fine micromodal/cotton-elastane [Composition PENDING APPROVAL]. Packaging direction: Matte minimal rigid box (single & 3-pack ready). Design: Contoured mid-thigh boxer brief with flatlock seams and brushed waistband. Core everyday comfort boxer brief with zero-logo waistband. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
- **Premium Cotton Undershirt** (`premium-cotton-undershirt` · SKU `AUR-FRM-005-BLA-L` · ID `aaa53a08-bd86-41bb-81ae-d8dad99f95b9`)
  - **Dept/Cat**: AUREN Form / Underwear | **Priority**: P4 | **Current Images**: 1
  - **Missing**: Secondary colourway: Black; Secondary colourway: Warm White; Secondary angle/detail view
  - **Brief**: Premium Cotton Undershirt (AUREN Form / Underwear). Primary colourway: Black (all colourways: Black, Warm White). Material/Spec: Proposed specification (pending supplier & lab approval): Fine-ribbed combed cotton [GSM PENDING APPROVAL]. Packaging direction: Matte minimal rigid box. Design: Long-line fine-rib undershirt cut slim to stay tucked all day. Invisible second-skin base layer beneath dress shirts. Visual direction: Editorial on-model studio front + angle + detail; warm neutral studio background (#F2EFE9), soft natural directional lighting, crisp material texture, no text or watermarks.
