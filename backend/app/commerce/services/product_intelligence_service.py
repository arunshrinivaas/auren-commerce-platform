"""AUREN 18.5 Product Intelligence service & non-inventive spec population."""

from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Product,
    ProductApparelSpec,
    ProductObjectSpec,
    ProductRitualSpec,
)
from app.commerce.schemas.product_intelligence import (
    AttributeProvenanceLiteral,
    ProductAttributeOut,
    ProductCompareOut,
    ProductIntelligenceOut,
    ProvenanceCountsOut,
    RelatedProductSummaryOut,
)
from app.commerce.services.fit_service import _infer_fit_classification

_COMPATIBLE_CATS: dict[str, tuple[str, ...]] = {
    "shirts": ("trousers", "denim", "outerwear", "footwear"),
    "t-shirts": ("denim", "trousers", "outerwear", "footwear"),
    "trousers": ("shirts", "knitwear", "outerwear", "footwear"),
    "denim": ("shirts", "t-shirts", "knitwear", "outerwear", "footwear"),
    "outerwear": ("shirts", "trousers", "denim", "knitwear"),
    "knitwear": ("trousers", "denim", "outerwear", "shirts"),
    "footwear": ("trousers", "denim", "shirts", "outerwear"),
    "underwear": ("shirts", "t-shirts", "trousers"),
    "skincare": ("body-care", "hair-styling", "fragrance"),
    "hair-styling": ("skincare", "grooming-tools"),
    "fragrance": ("skincare", "body-care"),
    "body-care": ("skincare", "fragrance"),
    "grooming-tools": ("skincare", "hair-styling"),
}


def _extract_gsm(text: str) -> int | None:
    m = re.search(r"\b(\d{2,3})\s*gsm\b", text, re.I)
    return int(m.group(1)) if m else None


def _extract_volume_ml(text: str) -> int | None:
    m = re.search(r"\b(\d{2,4})\s*ml\b", text, re.I)
    return int(m.group(1)) if m else None


def _infer_occasions(product: Product) -> list[str]:
    dept = (product.department.slug if product.department else "clothing").lower()
    cat = (product.category.slug if product.category else "").lower()
    text = f"{product.name} {product.subtitle} {product.description}".lower()
    if dept == "rituals":
        return ["Daily Grooming", "Travel Routine"]
    occasions: list[str] = ["Everyday", "Smart Casual"]
    if any(k in text for k in ("tailored", "pleated", "poplin", "derby", "loafer", "overcoat", "wool")):
        occasions.extend(["Business / Office", "Evening"])
    if cat in ("denim", "t-shirts", "sneakers", "underwear"):
        occasions.append("Weekend / Travel")
    return list(dict.fromkeys(occasions))


async def ensure_product_specs_populated(session: AsyncSession) -> dict[str, int]:
    """Populate empty product_apparel_specs / product_object_specs / product_ritual_specs
    strictly from existing Product text fields without inventing GSM, ingredients, or dimensions.
    """
    products = (
        await session.scalars(
            select(Product).options(
                selectinload(Product.department),
                selectinload(Product.category),
                selectinload(Product.apparel_spec),
                selectinload(Product.ritual_spec),
                selectinload(Product.object_spec),
            )
        )
    ).all()

    counts = {"apparel": 0, "ritual": 0, "object": 0}
    for p in products:
        dept = (p.department.slug if p.department else "clothing").lower()
        fit_cls = _infer_fit_classification(p)
        combined = f"{p.subtitle} {p.description} {p.fabric_and_care}".strip()

        if dept in ("clothing", "form", "footwear"):
            if p.apparel_spec is None:
                session.add(
                    ProductApparelSpec(
                        product_id=p.id,
                        silhouette=fit_cls.title(),
                        fabric_composition=p.fabric_and_care[:250] if p.fabric_and_care else "",
                        gsm_weight=_extract_gsm(combined),
                        weave_type="",
                        fit_profile=p.fit_notes[:115] if p.fit_notes else fit_cls.title(),
                        care_instructions=p.fabric_and_care or "",
                    )
                )
                counts["apparel"] += 1
        elif dept == "rituals":
            if p.ritual_spec is None:
                session.add(
                    ProductRitualSpec(
                        product_id=p.id,
                        skin_type="All",
                        formulation_notes=p.description[:500] if p.description else "",
                        key_actives_json="[]",
                        volume_ml=_extract_volume_ml(combined),
                        scent_profile="",
                        usage_ritual=p.fit_notes or "",
                        shelf_life_months=None,
                    )
                )
                counts["ritual"] += 1
        elif dept == "accessories":
            if p.object_spec is None:
                session.add(
                    ProductObjectSpec(
                        product_id=p.id,
                        material_origin=p.fabric_and_care[:195] if p.fabric_and_care else "",
                        dimensions_mm="",
                        weight_grams=None,
                        finish="",
                        craft_technique=p.subtitle[:195] if p.subtitle else "",
                    )
                )
                counts["object"] += 1

    if any(counts.values()):
        await session.commit()
    return counts


async def get_product_intelligence(
    session: AsyncSession, slug: str
) -> ProductIntelligenceOut | None:
    product = await session.scalar(
        select(Product)
        .options(
            selectinload(Product.department),
            selectinload(Product.category),
            selectinload(Product.variants),
            selectinload(Product.images),
            selectinload(Product.apparel_spec),
            selectinload(Product.ritual_spec),
            selectinload(Product.object_spec),
        )
        .where(Product.slug == slug, Product.is_active.is_(True))
    )
    if product is None:
        return None

    dept_slug = product.department.slug if product.department else "clothing"
    dept_name = product.department.name if product.department else "Clothing"
    cat_slug = product.category.slug if product.category else ""
    cat_name = product.category.name if product.category else ""
    is_enquiry_only = product.approval_status == "COMING_SOON"
    is_purchasable = (not is_enquiry_only) and any(
        v.is_active and v.stock_quantity > 0 for v in product.variants
    )

    verified_or_proposed: AttributeProvenanceLiteral = (
        "ESTIMATED_PROPOSED" if is_enquiry_only else "VERIFIED_PRODUCT_DATA"
    )

    story_attr = ProductAttributeOut(
        key="product_story",
        label="Product Story",
        value=product.description or product.subtitle or None,
        provenance="BRAND_EDITORIAL" if (product.description or product.subtitle) else "MISSING_UNCONFIRMED",
    )
    design_attr = ProductAttributeOut(
        key="design_and_construction",
        label="Design & Construction",
        value=product.subtitle or product.description or None,
        provenance="BRAND_EDITORIAL" if (product.subtitle or product.description) else "MISSING_UNCONFIRMED",
    )
    mat_val = (product.fabric_and_care or "").strip() or None
    mat_attr = ProductAttributeOut(
        key="materials_and_composition",
        label="Materials & Composition",
        value=mat_val,
        provenance=verified_or_proposed if mat_val else "MISSING_UNCONFIRMED",
        note=None if mat_val else "Material composition not confirmed by supplier.",
    )
    fit_val = (product.fit_notes or "").strip() or None
    fit_attr = ProductAttributeOut(
        key="fit_and_sizing",
        label="Fit & Sizing Guidance",
        value=fit_val,
        provenance=verified_or_proposed if fit_val else "MISSING_UNCONFIRMED",
        note=None if fit_val else "Garment dimensions not confirmed.",
    )
    care_attr = ProductAttributeOut(
        key="care_guidance",
        label="Care & Maintenance",
        value=mat_val,
        provenance=verified_or_proposed if mat_val else "MISSING_UNCONFIRMED",
        note=None if mat_val else "Follow physical care label; manufacturer care text not yet recorded.",
    )

    extra_attrs: list[ProductAttributeOut] = []
    warnings_attr: ProductAttributeOut | None = None
    custom_attr: ProductAttributeOut | None = None

    if dept_slug == "rituals":
        vol = product.ritual_spec.volume_ml if product.ritual_spec else _extract_volume_ml(
            f"{product.subtitle} {product.description}"
        )
        extra_attrs.append(
            ProductAttributeOut(
                key="volume_ml",
                label="Volume",
                value=f"{vol} ml" if vol else None,
                provenance=verified_or_proposed if vol else "MISSING_UNCONFIRMED",
                note=None if vol else "Volume not confirmed.",
            )
        )
        extra_attrs.append(
            ProductAttributeOut(
                key="ingredients",
                label="Verified Ingredients / Actives",
                value=None,
                provenance="MISSING_UNCONFIRMED",
                note="Full INCI ingredient list pending supplier/manufacturer verification.",
            )
        )
        warnings_attr = ProductAttributeOut(
            key="warnings_and_storage",
            label="Warnings & Storage",
            value=product.fabric_and_care or "Store in a cool, dry place away from direct sunlight.",
            provenance="BRAND_EDITORIAL",
        )
    elif dept_slug in ("clothing", "form", "footwear"):
        gsm = product.apparel_spec.gsm_weight if product.apparel_spec else _extract_gsm(
            f"{product.subtitle} {product.description} {product.fabric_and_care}"
        )
        extra_attrs.append(
            ProductAttributeOut(
                key="gsm_weight",
                label="Fabric Weight (GSM)",
                value=f"{gsm} GSM" if gsm else None,
                provenance=verified_or_proposed if gsm else "MISSING_UNCONFIRMED",
                note=None if gsm else "Exact GSM weight not confirmed.",
            )
        )
        extra_attrs.append(
            ProductAttributeOut(
                key="silhouette",
                label="Silhouette",
                value=_infer_fit_classification(product).title(),
                provenance="BRAND_EDITORIAL",
            )
        )
        if dept_slug == "form":
            custom_attr = ProductAttributeOut(
                key="customisation_options",
                label="Customisation & Fit Options",
                value="Standard AUREN Form sizing; eligible for Customised Essentials where configured.",
                provenance="BRAND_EDITORIAL",
            )
    elif dept_slug == "accessories":
        dims = product.object_spec.dimensions_mm if product.object_spec else ""
        extra_attrs.append(
            ProductAttributeOut(
                key="dimensions_mm",
                label="Dimensions",
                value=dims or None,
                provenance=verified_or_proposed if dims else "MISSING_UNCONFIRMED",
                note=None if dims else "Exact product dimensions not confirmed.",
            )
        )

    all_attrs = [story_attr, design_attr, mat_attr, fit_attr, care_attr, *extra_attrs]
    if warnings_attr:
        all_attrs.append(warnings_attr)
    if custom_attr:
        all_attrs.append(custom_attr)

    prov_counts = ProvenanceCountsOut(
        verified_product_data=sum(1 for a in all_attrs if a.provenance == "VERIFIED_PRODUCT_DATA"),
        brand_editorial=sum(1 for a in all_attrs if a.provenance == "BRAND_EDITORIAL"),
        estimated_proposed=sum(1 for a in all_attrs if a.provenance == "ESTIMATED_PROPOSED"),
        missing_unconfirmed=sum(1 for a in all_attrs if a.provenance == "MISSING_UNCONFIRMED"),
    )

    occasions = _infer_occasions(product)
    compat_cats = _COMPATIBLE_CATS.get(cat_slug, ("shirts", "trousers", "footwear"))
    candidates = (
        await session.scalars(
            select(Product)
            .options(
                selectinload(Product.department),
                selectinload(Product.category),
                selectinload(Product.variants),
                selectinload(Product.images),
            )
            .where(Product.is_active.is_(True), Product.id != product.id)
            .order_by(Product.approval_status.asc(), Product.slug.asc())
        )
    ).all()

    related: list[RelatedProductSummaryOut] = []
    for c in candidates:
        c_cat = c.category.slug if c.category else ""
        if c_cat not in compat_cats:
            continue
        c_enq = c.approval_status == "COMING_SOON"
        c_purch = (not c_enq) and any(v.is_active and v.stock_quantity > 0 for v in c.variants)
        img = next((im.image_path for im in c.images if im.is_primary and im.image_path), None)
        if not img and c.images:
            img = c.images[0].image_path
        related.append(
            RelatedProductSummaryOut(
                id=c.id,
                slug=c.slug,
                name=c.name,
                department=c.department.name if c.department else "Clothing",
                category=c.category.name if c.category else "",
                price_paise=c.price_paise,
                is_purchasable=c_purch,
                is_enquiry_only=c_enq,
                image_url=img,
                compatibility_reason=f"Pairs cleanly with {product.name} across {occasions[0].lower()} styling.",
            )
        )
        if len(related) >= 4:
            break

    return ProductIntelligenceOut(
        product_id=product.id,
        product_slug=product.slug,
        product_name=product.name,
        department_slug=dept_slug,
        department_name=dept_name,
        category_slug=cat_slug,
        category_name=cat_name,
        price_paise=product.price_paise,
        is_purchasable=is_purchasable,
        is_enquiry_only=is_enquiry_only,
        availability_label="Ready to Ship" if is_purchasable else "Available by Enquiry",
        product_story=story_attr,
        design_and_construction=design_attr,
        materials_and_composition=mat_attr,
        fit_and_sizing_guidance=fit_attr,
        care_guidance=care_attr,
        occasions_and_seasons=occasions,
        styling_notes=f"Recommended for {', '.join(occasions[:2])}.",
        warnings_and_storage=warnings_attr,
        customisation_options=custom_attr,
        attributes=all_attrs,
        provenance_summary=prov_counts,
        related_products=related,
    )


async def compare_products_intelligence(
    session: AsyncSession, slugs: list[str]
) -> ProductCompareOut:
    items: list[ProductIntelligenceOut] = []
    for slug in slugs[:4]:
        intel = await get_product_intelligence(session, slug.strip())
        if intel is not None:
            items.append(intel)
    return ProductCompareOut(products=items)
