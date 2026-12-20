# AUREN 18.0 — Customer Profile Experience Specification

## 1. Core Principle: Profile as the Source of Truth

The customer's Profile section (`/account` + `/account/preferences` + `/account/measurements`) is the **single customer-facing personal intelligence dashboard**. Every attribute used by Fit Intelligence, 3D Virtual Try-On, Personal Stylist, Commerce Intelligence, and Digital Wardrobe is inspectable, editable, source-attributed, and consent-controlled by the customer.

## 2. Six Profile Data Categories & Existing Model Reuse

| Category | Attributes | Existing Model Reused | Gap / Additive Extension |
|---|---|---|---|
| **1. Personal Information** | Name, email, phone, preferred units (`cm`/`in`), general sizing preferences | `Customer`, `CustomerPersonalisationProfile` | Add `preferred_units` + `preferred_sizes_json` |
| **2. Body Profile** | Height, optional weight, shoulder, chest, waist, hip, inseam, arm length, proportions, validation status | `CustomerMeasurementProfile` (`86` AES-256-GCM rows) | Store `source` (`CUSTOMER_CONFIRMED` / `CAMERA_ESTIMATED`), `is_validated`, `confidence`, `updated_at` inside encrypted payload / metadata |
| **3. Style Profile** | Preferred styles, silhouette/fit, preferred & excluded colours, materials/textures | `CustomerPersonalisationProfile` (`181` rows) | Add `excluded_colors_json`, `preferred_materials_json` |
| **4. Appearance Preferences** | Optional complexion palette, contrast & visualisation preferences | `CustomerPersonalisationProfile` | Add `appearance_preferences_json` (explicitly opt-in) |
| **5. Shopping Profile** | Budget min/max, preferred category sizes, category exclusions, shopping behaviour | `CustomerPersonalisationProfile` | Expose behavioural derivations with source & `"Reset / Exclude"` controls |
| **6. Lifestyle Profile** | Work, travel, casual, social, formal occasions & styling contexts | `CustomerPersonalisationProfile` (`preferred_occasions_json`) | Surface occasion tags with edit & explainability |

## 3. Attribute Transparency Contract

Every profile attribute exposed via API/UI carries:
- `value`: Current value
- `source`: `CUSTOMER_CONFIRMED` | `CAMERA_ESTIMATED` | `BEHAVIOUR_DERIVED` | `ALGORITHMIC_INFERENCE`
- `is_validated`: Boolean (`true` only for customer-confirmed facts)
- `confidence`: `0.0–1.0` (required for `CAMERA_ESTIMATED` / `ALGORITHMIC_INFERENCE`)
- `updated_at`: ISO-8601 timestamp
- `impact_explanation`: Plain-English explanation of how it shapes recommendations (e.g., `"Used to rank Relaxed-fit shirts and pre-select Size L in Fit Intelligence"`)

**Invariant**: Inferred or camera-estimated values **never** overwrite `CUSTOMER_CONFIRMED` values silently; they require explicit customer review and confirmation.

## 4. Category-Level Consent & Controls

Reuses `customer_consents` (`MEASUREMENT_STORAGE`, `PERSONALISATION`, `BEHAVIOURAL_PERSONALISATION`, `WARDROBE_STORAGE`, `CARE_REMINDERS`) and adds `CAMERA_PROPORTION_CAPTURE`:
- **Actions**: `View`, `Edit`, `Correct`, `Reset`, `Delete` per category.
- **3D Virtual Try-On Binding**: Consumes validated `CustomerMeasurementProfile` when available, highlights missing dimensions, shows estimation confidence, allows inline manual correction, and stores visual render state separately from authoritative body measurements.
