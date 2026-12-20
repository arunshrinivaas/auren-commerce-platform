# AUREN Intelligence — Milestone 13.1: Digital Wardrobe Architecture

## 1. Overview

Milestone 13.1 establishes the shared **Digital Wardrobe** foundation (`/intelligence/wardrobe`) for Personal Stylist (13.2), AI Outfit Visualizer (13.3), Fit Intelligence (13.4), and Post-Purchase Care (13.5).

## 2. Database Schema (Migration `017_digital_wardrobe`)

- `wardrobe_items`: `id`, `customer_id`, `source_type` (`CUSTOMER_OWNED` | `AUREN_PURCHASED`), `product_id`, `order_item_id`, `category`, `garment_type`, `name`, `notes`, `is_favourite`, `processing_status`, `is_deleted`, `deleted_at`, `created_at`, `updated_at`.
- `wardrobe_item_images`: `id`, `wardrobe_item_id`, `customer_id`, `storage_path`, `mime_type`, `file_size_bytes`, `width`, `height`, `sha256_hex`, `exif_stripped`, `is_deleted`, `created_at`.
- `wardrobe_item_attributes`: `id`, `wardrobe_item_id`, `dominant_colors_json`, `pattern`, `silhouette`, `style`, `visible_features_json`, `material`, `material_confirmed`, `ai_proposed_json`, `ai_confidence`, `customer_confirmed`, `updated_at`.
- `wardrobe_outfits` & `wardrobe_outfit_items`: Saved outfit collections referencing `wardrobe_items`.

## 3. Vision Provider & Resilience

- `backend/app/commerce/intelligence/vision.py` defines `VisionAnalysisProvider` with `GeminiVisionProvider` and `DeterministicFallbackVisionProvider`.
- Material/fabric stays unconfirmed (`material_confirmed=False`) unless verified by customer confirmation or an AUREN purchase record.
- If the external vision provider is unavailable or errors, onboarding degrades gracefully to `VISION_FALLBACK` + manual attribute confirmation.

## 4. Walk-In Closet Frontend (`/intelligence/wardrobe`)

- Implemented in `frontend/components/intelligence/WardrobeWalkInCloset.tsx` and `frontend/app/intelligence/wardrobe/page.tsx`:
  - **Hanging Rails** (Shirts, T-shirts, Trousers, Denim, Outerwear, Knitwear)
  - **Footwear Shelves** (Footwear)
  - **Accessories, Jewellery & Bags Compartments**
  - **Grooming Cabinet**
  - 3-mode onboarding (Upload Photo, Camera Capture `capture="environment"`, Verified AUREN Order) + Manual Entry, Confirmation modal, Garment Detail Drawer, and Saved Outfits builder.
