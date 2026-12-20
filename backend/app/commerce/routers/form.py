"""Form configuration, Atelier Bespoke commission, and Manufacturing endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import (
    get_cart_session_token,
    get_current_customer,
    get_optional_customer,
    require_roles,
)
from app.commerce.schemas.form import (
    AtelierManufacturingDetailOut,
    AtelierManufacturingSummaryOut,
    BespokeCommissionCreateIn,
    BespokeCommissionDetailOut,
    BespokeCommissionOut,
    FormConfigurationCreateIn,
    FormConfigurationOut,
    InternalNoteIn,
    ManufacturingOrderOut,
    ManufacturingStageUpdateIn,
    PatternApprovalIn,
    PatternRevisionCreateIn,
    PatternRevisionOut,
    RevisionRequestIn,
    StaffAssignmentIn,
    StaffGrantIn,
)
from app.commerce.services.form_service import (
    FormConflictError,
    FormEntitlementError,
    FormValidationError,
    approve_pattern_revision,
    create_bespoke_commission,
    create_form_configuration,
    create_pattern_revision,
    get_bespoke_commission_detail,
    get_form_options_for_product,
    list_bespoke_commissions,
    list_form_products,
    preview_form_configuration,
    request_pattern_revision,
)
from app.commerce.services.manufacturing_service import (
    ManufacturingAccessError,
    ManufacturingError,
    add_internal_production_note,
    admin_assign_staff,
    admin_grant_measurement_access,
    admin_revoke_measurement_grant,
    cancel_manufacturing_order,
    get_atelier_manufacturing_detail,
    get_manufacturing_order,
    list_atelier_manufacturing_orders,
    release_staff_assignment,
    staff_read_order_measurements,
    transition_manufacturing_stage,
)

router = APIRouter(tags=["form-and-manufacturing"])


@router.get("/form/products")
async def get_all_form_products(
    db: AsyncSession = Depends(get_commerce_db),
) -> list[dict]:
    return await list_form_products(db)


@router.get("/form/products/{slug}/options")
async def get_product_form_options(
    slug: str,
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    try:
        return await get_form_options_for_product(
            db, slug=slug, customer_id=customer.id if customer else None
        )
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/form/configurations/preview")
async def preview_configuration(
    payload: FormConfigurationCreateIn,
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    try:
        return await preview_form_configuration(
            db,
            customer_id=customer.id if customer else None,
            payload=payload,
        )
    except FormEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except FormConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))


@router.post(
    "/form/configurations",
    response_model=FormConfigurationOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_configuration(
    payload: FormConfigurationCreateIn,
    customer: Customer | None = Depends(get_optional_customer),
    session_token: str | None = Depends(get_cart_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> FormConfigurationOut:
    try:
        return await create_form_configuration(
            db,
            customer_id=customer.id if customer else None,
            session_token=session_token,
            payload=payload,
        )
    except FormEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except FormConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))


@router.post(
    "/bespoke/commissions",
    response_model=BespokeCommissionOut,
    status_code=status.HTTP_201_CREATED,
)
async def request_commission(
    payload: BespokeCommissionCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BespokeCommissionOut:
    try:
        return await create_bespoke_commission(
            db, customer_id=customer.id, payload=payload
        )
    except FormEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/bespoke/commissions", response_model=list[BespokeCommissionOut])
async def get_my_commissions(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[BespokeCommissionOut]:
    return await list_bespoke_commissions(db, customer_id=customer.id)


@router.get(
    "/bespoke/commissions/{commission_id}",
    response_model=BespokeCommissionDetailOut,
)
async def get_my_commission_detail(
    commission_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BespokeCommissionDetailOut:
    try:
        return await get_bespoke_commission_detail(
            db, commission_id=commission_id, customer_id=customer.id
        )
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post(
    "/bespoke/commissions/{commission_id}/request-revision",
    response_model=BespokeCommissionDetailOut,
)
async def customer_request_revision(
    commission_id: str,
    payload: RevisionRequestIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BespokeCommissionDetailOut:
    try:
        return await request_pattern_revision(
            db, commission_id=commission_id, customer_id=customer.id, payload=payload
        )
    except FormConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post(
    "/bespoke/commissions/{commission_id}/revisions",
    response_model=PatternRevisionOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_commission_revision(
    commission_id: str,
    payload: PatternRevisionCreateIn,
    staff: Customer = Depends(require_roles("ATELIER_STAFF", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> PatternRevisionOut:
    try:
        return await create_pattern_revision(
            db,
            commission_id=commission_id,
            staff_id=staff.id,
            is_admin=(staff.role == "ADMIN"),
            payload=payload,
        )
    except FormEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except FormConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post(
    "/bespoke/commissions/{commission_id}/approve",
    response_model=BespokeCommissionOut,
)
async def approve_commission_pattern(
    commission_id: str,
    payload: PatternApprovalIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BespokeCommissionOut:
    try:
        return await approve_pattern_revision(
            db, commission_id=commission_id, customer_id=customer.id, payload=payload
        )
    except FormConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except FormValidationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/mfg/orders/{production_code}", response_model=ManufacturingOrderOut)
async def get_mfg_order(
    production_code: str,
    actor: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ManufacturingOrderOut:
    try:
        return await get_manufacturing_order(
            db, production_code=production_code, actor=actor
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.patch(
    "/mfg/orders/{production_code}/stage",
    response_model=ManufacturingOrderOut,
)
async def update_mfg_stage(
    production_code: str,
    payload: ManufacturingStageUpdateIn,
    actor: Customer = Depends(require_roles("ATELIER_STAFF", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> ManufacturingOrderOut:
    try:
        return await transition_manufacturing_stage(
            db,
            production_code=production_code,
            to_status=payload.to_status,
            reason=payload.reason,
            actor=actor,
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post(
    "/mfg/orders/{production_code}/cancel",
    response_model=ManufacturingOrderOut,
)
async def cancel_mfg_order(
    production_code: str,
    payload: ManufacturingStageUpdateIn,
    actor: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ManufacturingOrderOut:
    try:
        return await cancel_manufacturing_order(
            db,
            production_code=production_code,
            reason=payload.reason,
            actor=actor,
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/mfg/orders/{production_code}/measurements")
async def read_mfg_measurements(
    production_code: str,
    staff: Customer = Depends(require_roles("ATELIER_STAFF")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    try:
        return await staff_read_order_measurements(
            db, production_code=production_code, staff=staff
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/admin/mfg/orders/{production_code}/assign")
async def assign_mfg_staff(
    production_code: str,
    payload: StaffAssignmentIn,
    admin: Customer = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str]:
    try:
        return await admin_assign_staff(
            db,
            target_type="MANUFACTURING_ORDER",
            target_id_or_code=production_code,
            staff_id=payload.staff_id,
            admin_id=admin.id,
            reason=payload.reason,
        )
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/admin/bespoke/commissions/{commission_id}/assign")
async def assign_commission_staff(
    commission_id: str,
    payload: StaffAssignmentIn,
    admin: Customer = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str]:
    try:
        return await admin_assign_staff(
            db,
            target_type="BESPOKE_COMMISSION",
            target_id_or_code=commission_id,
            staff_id=payload.staff_id,
            admin_id=admin.id,
            reason=payload.reason,
        )
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/atelier/mfg/orders", response_model=list[AtelierManufacturingSummaryOut])
async def list_atelier_orders(
    status_filter: str | None = None,
    assigned_filter: str | None = None,
    search: str | None = None,
    actor: Customer = Depends(require_roles("ATELIER_STAFF", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[AtelierManufacturingSummaryOut]:
    try:
        return await list_atelier_manufacturing_orders(
            db,
            actor=actor,
            status_filter=status_filter,
            assigned_filter=assigned_filter,
            search=search,
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.get(
    "/atelier/mfg/orders/{production_code}",
    response_model=AtelierManufacturingDetailOut,
)
async def get_atelier_order_detail(
    production_code: str,
    actor: Customer = Depends(require_roles("ATELIER_STAFF", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> AtelierManufacturingDetailOut:
    try:
        return await get_atelier_manufacturing_detail(
            db, production_code=production_code, actor=actor
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post(
    "/atelier/mfg/orders/{production_code}/notes",
    response_model=AtelierManufacturingDetailOut,
)
async def add_atelier_order_note(
    production_code: str,
    payload: InternalNoteIn,
    actor: Customer = Depends(require_roles("ATELIER_STAFF", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> AtelierManufacturingDetailOut:
    try:
        return await add_internal_production_note(
            db, production_code=production_code, note=payload.note, actor=actor
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/atelier/mfg/orders/{production_code}/release")
async def release_atelier_order_assignment(
    production_code: str,
    actor: Customer = Depends(require_roles("ATELIER_STAFF", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str | None]:
    try:
        return await release_staff_assignment(
            db, production_code=production_code, actor=actor
        )
    except ManufacturingAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/admin/mfg/orders/{production_code}/grants/{grant_id}/revoke")
async def revoke_mfg_measurement_access(
    production_code: str,
    grant_id: str,
    admin: Customer = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str]:
    try:
        return await admin_revoke_measurement_grant(
            db, production_code=production_code, grant_id=grant_id
        )
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/admin/mfg/orders/{production_code}/grants")
async def grant_mfg_measurement_access(
    production_code: str,
    payload: StaffGrantIn,
    admin: Customer = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    try:
        return await admin_grant_measurement_access(
            db,
            production_code=production_code,
            staff_id=payload.staff_id,
            admin_id=admin.id,
            expires_hours=payload.expires_hours,
        )
    except ManufacturingError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
