"""Form configuration validation, deterministic pricing, hashing, and bespoke commissions."""

from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    BespokeCommission,
    BespokeOption,
    BespokeOptionGroup,
    CustomerApproval,
    CustomerConsent,
    CustomerMeasurementProfile,
    FormBasePattern,
    FormFabricMaterial,
    ManufacturingOrder,
    PatternRevision,
    Product,
    ProductConfiguration,
    ProductPatternBinding,
)
from app.commerce.schemas.form import (
    BespokeCommissionCreateIn,
    BespokeCommissionDetailOut,
    BespokeCommissionOut,
    CommissionManufacturingSummaryOut,
    CustomerApprovalOut,
    CustomerPatternRevisionOut,
    FormConfigurationCreateIn,
    FormConfigurationOut,
    PatternApprovalIn,
    PatternRevisionCreateIn,
    PatternRevisionOut,
    RevisionRequestIn,
)
from app.commerce.services.entitlement_service import resolve_customer_entitlements
from app.core.encryption import decrypt_measurements

TIER_RANK = {"STANDARD": 0, "PRIVE": 10, "ATELIER": 20}


class FormValidationError(ValueError):
    """Raised when configuration compatibility, measurements, or rules fail."""


class FormEntitlementError(PermissionError):
    """Raised when customer membership or consent is insufficient."""


class FormConflictError(RuntimeError):
    """Raised when fabric stock or commission state conflicts."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _compute_config_hash(canonical: dict[str, Any]) -> str:
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


async def list_form_products(session: AsyncSession) -> list[dict[str, Any]]:
    """Return active, APPROVED Form & Bespoke products for storefront discovery."""
    rows = (
        await session.scalars(
            select(Product)
            .where(
                Product.is_active.is_(True),
                Product.approval_status == "APPROVED",
                Product.fulfillment_mode.in_(("CUSTOMISED_ESSENTIAL", "ATELIER_BESPOKE")),
            )
            .options(selectinload(Product.images))
            .order_by(Product.created_at.desc())
        )
    ).all()
    return [
        {
            "id": p.id,
            "slug": p.slug,
            "sku_prefix": p.sku_prefix,
            "name": p.name,
            "subtitle": p.subtitle,
            "price_paise": p.price_paise,
            "currency": p.currency,
            "fulfillment_mode": p.fulfillment_mode,
            "required_membership_tier": p.required_membership_tier,
            "primary_image_path": next(
                (i.image_path for i in p.images if i.image_path and i.is_primary),
                next((i.image_path for i in p.images if i.image_path), None),
            ),
        }
        for p in rows
    ]


async def get_form_options_for_product(
    session: AsyncSession,
    *,
    slug: str,
    customer_id: str | None = None,
) -> dict[str, Any]:
    """Return available patterns, fabrics, and option groups annotated by caller's tier."""
    product = await session.scalar(
        select(Product).where(
            Product.slug == slug,
            Product.is_active.is_(True),
            Product.approval_status == "APPROVED",
        )
    )
    if product is None:
        raise FormValidationError(f"Product '{slug}' not found.")

    caller_rank = 0
    if customer_id:
        resolved = await resolve_customer_entitlements(session, customer_id)
        caller_rank = resolved.rank

    bindings = (
        await session.scalars(
            select(ProductPatternBinding).where(
                ProductPatternBinding.product_id == product.id,
                ProductPatternBinding.is_active.is_(True),
            )
        )
    ).all()
    pattern_ids = [b.pattern_id for b in bindings]
    patterns = (
        (
            await session.scalars(
                select(FormBasePattern).where(
                    FormBasePattern.id.in_(pattern_ids),
                    FormBasePattern.is_active.is_(True),
                )
            )
        ).all()
        if pattern_ids
        else []
    )

    fabrics = (
        await session.scalars(
            select(FormFabricMaterial).where(FormFabricMaterial.is_active.is_(True))
        )
    ).all()

    groups = (
        await session.scalars(
            select(BespokeOptionGroup)
            .where(BespokeOptionGroup.product_id == product.id)
            .options(selectinload(BespokeOptionGroup.options))
            .order_by(BespokeOptionGroup.display_order.asc())
        )
    ).all()

    return {
        "product_id": product.id,
        "slug": product.slug,
        "fulfillment_mode": product.fulfillment_mode,
        "base_price_paise": product.price_paise,
        "patterns": [
            {
                "id": p.id,
                "pattern_code": p.pattern_code,
                "pattern_version": p.pattern_version,
                "garment_type": p.garment_type,
                "measurement_schema": json.loads(p.measurement_schema_json or "{}"),
                "fabric_consumption_mm": p.fabric_consumption_mm,
            }
            for p in patterns
        ],
        "fabrics": [
            {
                "id": f.id,
                "material_code": f.material_code,
                "fabric_version": f.fabric_version,
                "name": f.name,
                "composition": f.composition,
                "surcharge_paise": f.surcharge_paise,
                "available_meters_mm": f.available_meters_mm,
                "required_membership_tier": f.required_membership_tier,
                "eligible": caller_rank >= TIER_RANK.get(f.required_membership_tier, 0),
            }
            for f in fabrics
        ],
        "option_groups": [
            {
                "id": g.id,
                "group_code": g.group_code,
                "name": g.name,
                "is_required": g.is_required,
                "options": [
                    {
                        "id": o.id,
                        "option_code": o.option_code,
                        "option_version": o.option_version,
                        "label": o.label,
                        "charge_category": o.charge_category,
                        "surcharge_paise": o.surcharge_paise,
                        "required_membership_tier": o.required_membership_tier,
                        "eligible": caller_rank >= TIER_RANK.get(o.required_membership_tier, 0),
                        "compatible_pattern_codes": json.loads(
                            o.compatible_pattern_codes_json or "[]"
                        ),
                        "incompatible_option_codes": json.loads(
                            o.incompatible_option_codes_json or "[]"
                        ),
                    }
                    for o in g.options
                    if o.is_active
                ],
            }
            for g in groups
        ],
    }


async def evaluate_configuration(
    session: AsyncSession,
    *,
    product: Product,
    pattern_id: str,
    fabric_id: str,
    option_ids: list[str],
    measurement_profile_id: str | None,
    commission_id: str | None,
    customer_id: str | None,
    allow_missing_measurements: bool = False,
) -> dict[str, Any]:
    """Validate rules, entitlements, measurements, and compute deterministic price & hash."""
    if product.fulfillment_mode not in ("CUSTOMISED_ESSENTIAL", "ATELIER_BESPOKE"):
        raise FormValidationError("Product does not support Form customisation.")

    caller_rank = 0
    if customer_id:
        resolved = await resolve_customer_entitlements(session, customer_id)
        caller_rank = resolved.rank

    req_prod_rank = TIER_RANK.get(product.required_membership_tier, 0)
    if caller_rank < req_prod_rank:
        raise FormEntitlementError(
            f"Membership tier '{product.required_membership_tier}' is required for {product.name}."
        )

    binding = await session.scalar(
        select(ProductPatternBinding).where(
            ProductPatternBinding.product_id == product.id,
            ProductPatternBinding.pattern_id == pattern_id,
            ProductPatternBinding.is_active.is_(True),
        )
    )
    pattern = (
        await session.scalar(
            select(FormBasePattern).where(
                FormBasePattern.id == pattern_id, FormBasePattern.is_active.is_(True)
            )
        )
        if binding
        else None
    )
    if binding is None or pattern is None or binding.pattern_version != pattern.pattern_version:
        raise FormValidationError("Selected base pattern is invalid or superseded.")

    fabric = await session.scalar(
        select(FormFabricMaterial).where(
            FormFabricMaterial.id == fabric_id, FormFabricMaterial.is_active.is_(True)
        )
    )
    if fabric is None:
        raise FormValidationError("Selected fabric is invalid or inactive.")
    if caller_rank < TIER_RANK.get(fabric.required_membership_tier, 0):
        raise FormEntitlementError(
            f"Membership tier '{fabric.required_membership_tier}' is required for fabric '{fabric.name}'."
        )
    if fabric.available_meters_mm < pattern.fabric_consumption_mm:
        raise FormConflictError(
            f"Insufficient fabric '{fabric.name}' available for pattern consumption."
        )

    groups = (
        await session.scalars(
            select(BespokeOptionGroup)
            .where(BespokeOptionGroup.product_id == product.id)
            .options(selectinload(BespokeOptionGroup.options))
        )
    ).all()
    option_by_id: dict[str, tuple[BespokeOptionGroup, BespokeOption]] = {}
    for g in groups:
        for o in g.options:
            if o.is_active:
                option_by_id[o.id] = (g, o)

    selected_options: list[BespokeOption] = []
    selected_group_ids: set[str] = set()
    for oid in option_ids:
        if oid not in option_by_id:
            raise FormValidationError(f"Option '{oid}' is invalid or inactive for this product.")
        grp, opt = option_by_id[oid]
        if caller_rank < TIER_RANK.get(opt.required_membership_tier, 0):
            raise FormEntitlementError(
                f"Membership tier '{opt.required_membership_tier}' is required for option '{opt.label}'."
            )
        compat_patterns = json.loads(opt.compatible_pattern_codes_json or "[]")
        if compat_patterns and pattern.pattern_code not in compat_patterns:
            raise FormValidationError(
                f"Option '{opt.label}' is incompatible with pattern '{pattern.pattern_code}'."
            )
        selected_options.append(opt)
        selected_group_ids.add(grp.id)

    for g in groups:
        if g.is_required and g.id not in selected_group_ids:
            raise FormValidationError(f"Required option group '{g.name}' must be selected.")

    selected_codes = {o.option_code for o in selected_options}
    for o in selected_options:
        incompat = set(json.loads(o.incompatible_option_codes_json or "[]"))
        conflict = incompat & (selected_codes - {o.option_code})
        if conflict:
            raise FormValidationError(
                f"Option '{o.label}' conflicts with {', '.join(sorted(conflict))}."
            )

    # Measurement validation
    meas_schema = json.loads(pattern.measurement_schema_json or "{}")
    required_keys: list[str] = meas_schema.get("required", [])
    bounds: dict[str, list[float]] = meas_schema.get("bounds", {})
    meas_version: int | None = None

    if measurement_profile_id:
        if not customer_id:
            raise FormEntitlementError("Authentication required to use saved measurements.")
        consent = await session.scalar(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == customer_id,
                CustomerConsent.consent_type == "MEASUREMENT_STORAGE",
            )
        )
        if consent is None or not consent.granted:
            raise FormEntitlementError("Active MEASUREMENT_STORAGE consent is required.")

        m_profile = await session.scalar(
            select(CustomerMeasurementProfile).where(
                CustomerMeasurementProfile.id == measurement_profile_id,
                CustomerMeasurementProfile.customer_id == customer_id,
                CustomerMeasurementProfile.is_active.is_(True),
            )
        )
        if m_profile is None or m_profile.encrypted_payload is None or m_profile.nonce is None:
            raise FormValidationError("Measurement profile not found.")
        meas_version = m_profile.measurement_version

        meas_values = decrypt_measurements(
            ciphertext=m_profile.encrypted_payload,
            nonce=m_profile.nonce,
            key_version=m_profile.key_version,
            payload_version=m_profile.payload_version,
            customer_id=customer_id,
            profile_id=m_profile.id,
        )
        for req_k in required_keys:
            if req_k not in meas_values:
                raise FormValidationError(f"Missing required measurement '{req_k}'.")
        for k, val in meas_values.items():
            if k in bounds:
                lo, hi = bounds[k]
                if not (lo <= float(val) <= hi):
                    raise FormValidationError(
                        f"Measurement '{k}' ({val}) outside valid range [{lo}, {hi}]."
                    )
    elif required_keys and not allow_missing_measurements:
        if customer_id is None and product.fulfillment_mode == "CUSTOMISED_ESSENTIAL":
            raise FormEntitlementError(
                "Login and explicit measurement consent are required to save measurements."
            )
        raise FormValidationError("A validated measurement profile is required.")

    # Atelier Bespoke commission & approval gate
    approval_id: str | None = None
    bespoke_fee = 0
    if product.fulfillment_mode == "ATELIER_BESPOKE":
        if not customer_id:
            raise FormEntitlementError("Authentication required for Atelier Bespoke.")
        bespoke_consent = await session.scalar(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == customer_id,
                CustomerConsent.consent_type == "BESPOKE_PRODUCTION",
            )
        )
        if bespoke_consent is None or not bespoke_consent.granted:
            raise FormEntitlementError("Active BESPOKE_PRODUCTION consent is required.")

        if not commission_id:
            raise FormConflictError("Approved bespoke commission is required.")
        commission = await session.scalar(
            select(BespokeCommission).where(
                BespokeCommission.id == commission_id,
                BespokeCommission.customer_id == customer_id,
                BespokeCommission.product_id == product.id,
            )
        )
        if commission is None or commission.status not in (
            "CLIENT_APPROVED",
            "FINAL_CONFIG_PRICED",
        ):
            raise FormConflictError(
                "Bespoke commission must have CLIENT_APPROVED pattern before configuration."
            )
        approval = await session.scalar(
            select(CustomerApproval)
            .where(CustomerApproval.commission_id == commission.id)
            .order_by(CustomerApproval.approved_at.desc())
        )
        if approval is None:
            raise FormConflictError("Customer pattern approval record is missing.")
        approval_id = approval.id
        bespoke_fee = commission.bespoke_fee_paise

    # Deterministic pricing breakdown
    construction_charge = sum(
        o.surcharge_paise for o in selected_options if o.charge_category in ("FIT", "CONSTRUCTION", "FINISHING")
    )
    personalisation_charge = sum(
        o.surcharge_paise for o in selected_options if o.charge_category == "PERSONALISATION"
    )
    total_unit_price = (
        product.price_paise
        + fabric.surcharge_paise
        + construction_charge
        + personalisation_charge
        + bespoke_fee
    )
    price_breakdown = {
        "base_product_price_paise": product.price_paise,
        "fabric_surcharge_paise": fabric.surcharge_paise,
        "construction_and_finishing_paise": construction_charge,
        "personalisation_paise": personalisation_charge,
        "bespoke_development_paise": bespoke_fee,
        "total_unit_price_paise": total_unit_price,
    }

    sorted_opts = sorted(
        [
            {
                "id": o.id,
                "code": o.option_code,
                "version": o.option_version,
                "label": o.label,
                "category": o.charge_category,
                "surcharge_paise": o.surcharge_paise,
            }
            for o in selected_options
        ],
        key=lambda x: x["id"],
    )

    canonical = {
        "product_id": product.id,
        "pattern_id": pattern.id,
        "pattern_version": pattern.pattern_version,
        "fabric_id": fabric.id,
        "fabric_version": fabric.fabric_version,
        "options": [(o["id"], o["version"]) for o in sorted_opts],
        "measurement_profile_id": measurement_profile_id,
        "measurement_version": meas_version,
        "commission_id": commission_id,
        "approval_id": approval_id,
    }
    config_hash = _compute_config_hash(canonical)

    return {
        "pattern": pattern,
        "fabric": fabric,
        "selected_options": sorted_opts,
        "measurement_version": meas_version,
        "approval_id": approval_id,
        "price_breakdown": price_breakdown,
        "total_unit_price_paise": total_unit_price,
        "config_hash": config_hash,
    }


async def preview_form_configuration(
    session: AsyncSession,
    *,
    customer_id: str | None,
    payload: FormConfigurationCreateIn,
) -> dict[str, Any]:
    """Return server-calculated pricing breakdown and compatibility preview without persisting."""
    product = await session.scalar(
        select(Product).where(
            Product.slug == payload.product_slug,
            Product.is_active.is_(True),
            Product.approval_status == "APPROVED",
        )
    )
    if product is None:
        raise FormValidationError(f"Product '{payload.product_slug}' not found.")

    evaluated = await evaluate_configuration(
        session,
        product=product,
        pattern_id=payload.pattern_id,
        fabric_id=payload.fabric_id,
        option_ids=payload.option_ids,
        measurement_profile_id=payload.measurement_profile_id,
        commission_id=payload.commission_id,
        customer_id=customer_id,
        allow_missing_measurements=True,
    )
    return {
        "price_breakdown": evaluated["price_breakdown"],
        "computed_unit_price_paise": evaluated["total_unit_price_paise"],
        "config_hash": evaluated["config_hash"],
    }


async def create_form_configuration(
    session: AsyncSession,
    *,
    customer_id: str | None,
    session_token: str | None,
    payload: FormConfigurationCreateIn,
) -> FormConfigurationOut:
    product = await session.scalar(
        select(Product).where(
            Product.slug == payload.product_slug,
            Product.is_active.is_(True),
            Product.approval_status == "APPROVED",
        )
    )
    if product is None:
        raise FormValidationError(f"Product '{payload.product_slug}' not found.")

    evaluated = await evaluate_configuration(
        session,
        product=product,
        pattern_id=payload.pattern_id,
        fabric_id=payload.fabric_id,
        option_ids=payload.option_ids,
        measurement_profile_id=payload.measurement_profile_id,
        commission_id=payload.commission_id,
        customer_id=customer_id,
    )

    now = _utcnow()
    cfg = ProductConfiguration(
        product_id=product.id,
        customer_id=customer_id,
        session_token=session_token,
        base_pattern_id=evaluated["pattern"].id,
        pattern_version=evaluated["pattern"].pattern_version,
        fabric_id=evaluated["fabric"].id,
        fabric_version=evaluated["fabric"].fabric_version,
        measurement_profile_id=payload.measurement_profile_id,
        measurement_version=evaluated["measurement_version"],
        commission_id=payload.commission_id,
        approval_id=evaluated["approval_id"],
        option_catalog_version=1,
        config_hash=evaluated["config_hash"],
        selected_options_json=json.dumps(evaluated["selected_options"]),
        pricing_version=1,
        price_breakdown_json=json.dumps(evaluated["price_breakdown"]),
        computed_unit_price_paise=evaluated["total_unit_price_paise"],
        status="DRAFT",
        expires_at=now + timedelta(days=30),
        created_at=now,
        updated_at=now,
    )
    session.add(cfg)

    if payload.commission_id:
        comm = await session.scalar(
            select(BespokeCommission).where(BespokeCommission.id == payload.commission_id)
        )
        if comm is not None and comm.status == "CLIENT_APPROVED":
            comm.status = "FINAL_CONFIG_PRICED"
            comm.updated_at = now

    await session.commit()
    await session.refresh(cfg)

    return FormConfigurationOut(
        id=cfg.id,
        product_id=cfg.product_id,
        base_pattern_id=cfg.base_pattern_id,
        pattern_version=cfg.pattern_version,
        fabric_id=cfg.fabric_id,
        fabric_version=cfg.fabric_version,
        measurement_profile_id=cfg.measurement_profile_id,
        measurement_version=cfg.measurement_version,
        commission_id=cfg.commission_id,
        approval_id=cfg.approval_id,
        config_hash=cfg.config_hash,
        pricing_version=cfg.pricing_version,
        price_breakdown=evaluated["price_breakdown"],
        computed_unit_price_paise=cfg.computed_unit_price_paise,
        status=cfg.status,
        created_at=cfg.created_at,
    )


async def create_bespoke_commission(
    session: AsyncSession,
    *,
    customer_id: str,
    payload: BespokeCommissionCreateIn,
) -> BespokeCommissionOut:
    product = await session.scalar(
        select(Product).where(
            Product.slug == payload.product_slug,
            Product.is_active.is_(True),
            Product.approval_status == "APPROVED",
            Product.fulfillment_mode == "ATELIER_BESPOKE",
        )
    )
    if product is None:
        raise FormValidationError("Atelier Bespoke product not found.")

    resolved = await resolve_customer_entitlements(session, customer_id)
    if not resolved.entitlements.get("can_request_bespoke_consultation", False):
        raise FormEntitlementError("PRIVE or ATELIER membership is required for bespoke consultations.")
    if resolved.rank < TIER_RANK.get(product.required_membership_tier, 0):
        raise FormEntitlementError("Insufficient membership tier for this bespoke service.")

    comm_num = f"BSP-{_utcnow().year}-{secrets.token_hex(3).upper()}"
    comm = BespokeCommission(
        commission_number=comm_num,
        customer_id=customer_id,
        product_id=product.id,
        status="REQUESTED",
        consultation_notes=payload.consultation_notes.strip(),
        bespoke_fee_paise=0,
    )
    session.add(comm)
    await session.commit()
    await session.refresh(comm)
    return BespokeCommissionOut.model_validate(comm)


async def list_bespoke_commissions(
    session: AsyncSession, *, customer_id: str
) -> list[BespokeCommissionOut]:
    rows = (
        await session.scalars(
            select(BespokeCommission)
            .where(BespokeCommission.customer_id == customer_id)
            .order_by(BespokeCommission.created_at.desc())
        )
    ).all()
    product_ids = list({r.product_id for r in rows})
    product_map: dict[str, Product] = {}
    if product_ids:
        prods = (
            await session.scalars(select(Product).where(Product.id.in_(product_ids)))
        ).all()
        product_map = {p.id: p for p in prods}

    results: list[BespokeCommissionOut] = []
    for r in rows:
        out = BespokeCommissionOut.model_validate(r)
        prod = product_map.get(r.product_id)
        if prod is not None:
            out.product_slug = prod.slug
            out.product_name = prod.name
        results.append(out)
    return results


async def get_bespoke_commission_detail(
    session: AsyncSession, *, commission_id: str, customer_id: str
) -> BespokeCommissionDetailOut:
    comm = await session.scalar(
        select(BespokeCommission).where(
            BespokeCommission.id == commission_id,
            BespokeCommission.customer_id == customer_id,
        )
    )
    if comm is None:
        raise FormValidationError("Bespoke commission not found.")

    prod = await session.scalar(select(Product).where(Product.id == comm.product_id))
    revs = (
        await session.scalars(
            select(PatternRevision)
            .where(PatternRevision.commission_id == commission_id)
            .order_by(PatternRevision.revision_number.desc())
        )
    ).all()
    approvals = (
        await session.scalars(
            select(CustomerApproval)
            .where(CustomerApproval.commission_id == commission_id)
            .order_by(CustomerApproval.approved_at.desc())
        )
    ).all()
    mfg = await session.scalar(
        select(ManufacturingOrder)
        .where(ManufacturingOrder.commission_id == commission_id)
        .order_by(ManufacturingOrder.created_at.desc())
    )

    out = BespokeCommissionDetailOut.model_validate(comm)
    if prod is not None:
        out.product_slug = prod.slug
        out.product_name = prod.name
    out.revisions = [
        CustomerPatternRevisionOut(
            id=rv.id,
            commission_id=rv.commission_id,
            revision_number=rv.revision_number,
            pattern_notes=rv.pattern_notes,
            status=rv.status,
            created_at=rv.created_at,
        )
        for rv in revs
    ]
    out.approvals = [
        CustomerApprovalOut(
            id=ap.id,
            pattern_revision_id=ap.pattern_revision_id,
            approval_hash=ap.approval_hash,
            notes=ap.notes,
            approved_at=ap.approved_at,
        )
        for ap in approvals
    ]
    if mfg is not None:
        out.manufacturing_order = CommissionManufacturingSummaryOut(
            production_code=mfg.production_code,
            status=mfg.status,
            updated_at=mfg.updated_at,
        )
    return out


async def create_pattern_revision(
    session: AsyncSession,
    *,
    commission_id: str,
    staff_id: str,
    is_admin: bool,
    payload: PatternRevisionCreateIn,
) -> PatternRevisionOut:
    comm = await session.scalar(
        select(BespokeCommission).where(BespokeCommission.id == commission_id)
    )
    if comm is None:
        raise FormValidationError("Bespoke commission not found.")
    if not is_admin and comm.assigned_atelier_id != staff_id:
        raise FormEntitlementError("Commission is not assigned to this atelier staff member.")
    if comm.status not in (
        "REQUESTED",
        "CONSULTATION_SCHEDULED",
        "MEASUREMENT_VALIDATION",
        "PATTERN_DEVELOPMENT",
        "AWAITING_CLIENT_APPROVAL",
    ):
        raise FormConflictError(f"Cannot add pattern revision in status '{comm.status}'.")

    # Mark any prior awaiting revisions as SUPERSEDED so they cannot be approved
    prior_revs = (
        await session.scalars(
            select(PatternRevision).where(
                PatternRevision.commission_id == commission_id,
                PatternRevision.status == "AWAITING_CLIENT_APPROVAL",
            )
        )
    ).all()
    for prev_rev in prior_revs:
        prev_rev.status = "SUPERSEDED"

    max_rev = (
        await session.scalar(
            select(func.max(PatternRevision.revision_number)).where(
                PatternRevision.commission_id == commission_id
            )
        )
    ) or 0

    rev = PatternRevision(
        commission_id=commission_id,
        revision_number=int(max_rev) + 1,
        pattern_notes=payload.pattern_notes.strip(),
        measurement_adjustments_ref=payload.measurement_adjustments_ref.strip(),
        status="AWAITING_CLIENT_APPROVAL",
        created_by_staff_id=staff_id,
    )
    comm.status = "AWAITING_CLIENT_APPROVAL"
    comm.updated_at = _utcnow()
    session.add(rev)
    await session.commit()
    await session.refresh(rev)
    return PatternRevisionOut.model_validate(rev)


async def request_pattern_revision(
    session: AsyncSession,
    *,
    commission_id: str,
    customer_id: str,
    payload: RevisionRequestIn,
) -> BespokeCommissionDetailOut:
    """Allow the owning customer to request changes on the active pattern revision."""
    comm = await session.scalar(
        select(BespokeCommission).where(
            BespokeCommission.id == commission_id,
            BespokeCommission.customer_id == customer_id,
        )
    )
    if comm is None:
        raise FormValidationError("Bespoke commission not found.")

    active_rev = await session.scalar(
        select(PatternRevision)
        .where(
            PatternRevision.commission_id == commission_id,
            PatternRevision.status == "AWAITING_CLIENT_APPROVAL",
        )
        .order_by(PatternRevision.revision_number.desc())
    )
    if active_rev is None:
        raise FormConflictError("No active revision awaiting approval to request changes on.")

    active_rev.status = "REVISION_REQUESTED"
    comm.status = "PATTERN_DEVELOPMENT"
    note_line = f"[Client Revision Request] {payload.notes.strip()}"
    comm.consultation_notes = (
        f"{comm.consultation_notes}\n{note_line}".strip()
        if comm.consultation_notes
        else note_line
    )
    comm.updated_at = _utcnow()
    await session.commit()
    return await get_bespoke_commission_detail(
        session, commission_id=commission_id, customer_id=customer_id
    )


async def approve_pattern_revision(
    session: AsyncSession,
    *,
    commission_id: str,
    customer_id: str,
    payload: PatternApprovalIn,
) -> BespokeCommissionOut:
    comm = await session.scalar(
        select(BespokeCommission).where(
            BespokeCommission.id == commission_id,
            BespokeCommission.customer_id == customer_id,
        )
    )
    if comm is None:
        raise FormValidationError("Bespoke commission not found.")

    rev = await session.scalar(
        select(PatternRevision).where(
            PatternRevision.id == payload.pattern_revision_id,
            PatternRevision.commission_id == commission_id,
        )
    )
    if rev is None:
        raise FormValidationError("Pattern revision not found.")
    if rev.status == "SUPERSEDED":
        raise FormConflictError("Cannot approve a superseded pattern revision.")
    if rev.status != "AWAITING_CLIENT_APPROVAL":
        raise FormConflictError(
            f"Revision v{rev.revision_number} is in status '{rev.status}' and cannot be approved."
        )

    now = _utcnow()
    approval_hash = hashlib.sha256(
        f"{commission_id}:{rev.id}:{customer_id}:{now.isoformat()}".encode("utf-8")
    ).hexdigest()

    rev.status = "APPROVED"
    comm.status = "CLIENT_APPROVED"
    comm.updated_at = now
    session.add(
        CustomerApproval(
            commission_id=commission_id,
            pattern_revision_id=rev.id,
            customer_id=customer_id,
            approval_hash=approval_hash,
            notes=payload.notes.strip(),
            approved_at=now,
        )
    )
    await session.commit()
    await session.refresh(comm)
    return BespokeCommissionOut.model_validate(comm)
