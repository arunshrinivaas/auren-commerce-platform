"""Manufacturing state machine, staff assignments, measurement grants, and cancellations."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.models import (
    AssignmentAuditLog,
    BespokeCommission,
    Customer,
    CustomerApproval,
    FormFabricMaterial,
    ManufacturingOrder,
    ManufacturingStageLog,
    MeasurementAccessLog,
    Order,
    OrderItem,
    OrderMeasurementSnapshot,
    PatternRevision,
    StaffMeasurementGrant,
)
from app.commerce.schemas.form import (
    AssignmentAuditLogOut,
    AtelierManufacturingDetailOut,
    AtelierManufacturingSummaryOut,
    ManufacturingOrderOut,
    ManufacturingStageLogOut,
    StaffCandidateOut,
)
from app.core.encryption import decrypt_measurements

ALLOWED_STAFF_TRANSITIONS: dict[str, set[str]] = {
    "ORDER_ACCEPTED": {"MEASUREMENT_VALIDATION", "MATERIAL_ALLOCATION", "ON_HOLD"},
    "MEASUREMENT_VALIDATION": {"MATERIAL_ALLOCATION", "ON_HOLD"},
    "MATERIAL_ALLOCATION": {"IN_PRODUCTION", "ON_HOLD"},
    "IN_PRODUCTION": {"QUALITY_INSPECTION", "ON_HOLD"},
    "QUALITY_INSPECTION": {"READY_FOR_DISPATCH", "IN_PRODUCTION", "ON_HOLD"},
    "READY_FOR_DISPATCH": {"COMPLETED"},
}

PRE_ALLOCATION_CANCEL_STATES = {"ORDER_ACCEPTED", "MEASUREMENT_VALIDATION"}
TERMINAL_STATES = {"COMPLETED", "CANCELLED"}


class ManufacturingError(ValueError):
    """Raised on invalid manufacturing state transitions or missing orders."""


class ManufacturingAccessError(PermissionError):
    """Raised when staff assignment, ownership, or measurement grant fails."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _serialize_mfg(mfg: ManufacturingOrder) -> ManufacturingOrderOut:
    return ManufacturingOrderOut(
        id=mfg.id,
        production_code=mfg.production_code,
        order_item_id=mfg.order_item_id,
        commission_id=mfg.commission_id,
        fabric_id=mfg.fabric_id,
        fabric_reserved_mm=mfg.fabric_reserved_mm,
        fabric_consumed=mfg.fabric_consumed,
        fulfillment_mode=mfg.fulfillment_mode,
        status=mfg.status,
        assigned_atelier_id=mfg.assigned_atelier_id,
        spec_snapshot=json.loads(mfg.spec_snapshot_json or "{}"),
        instructions_text=mfg.instructions_text,
        created_at=mfg.created_at,
        updated_at=mfg.updated_at,
    )


async def get_manufacturing_order(
    session: AsyncSession,
    *,
    production_code: str,
    actor: Customer,
) -> ManufacturingOrderOut:
    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")

    if actor.role == "ADMIN":
        return _serialize_mfg(mfg)
    if actor.role == "ATELIER_STAFF":
        if mfg.assigned_atelier_id != actor.id:
            raise ManufacturingAccessError("Manufacturing order is not assigned to you.")
        return _serialize_mfg(mfg)

    # Customer can view their own order's manufacturing summary
    oi = await session.scalar(select(OrderItem).where(OrderItem.id == mfg.order_item_id))
    order = (
        await session.scalar(select(Order).where(Order.id == oi.order_id))
        if oi
        else None
    )
    if order is None or order.customer_id != actor.id:
        raise ManufacturingAccessError("Access denied.")
    out = _serialize_mfg(mfg)
    out.instructions_text = ""
    out.assigned_atelier_id = None
    return out


async def transition_manufacturing_stage(
    session: AsyncSession,
    *,
    production_code: str,
    to_status: str,
    reason: str,
    actor: Customer,
) -> ManufacturingOrderOut:
    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    if mfg.status in TERMINAL_STATES:
        raise ManufacturingError(f"Cannot transition terminal status '{mfg.status}'.")

    if actor.role == "ATELIER_STAFF":
        if mfg.assigned_atelier_id != actor.id:
            raise ManufacturingAccessError("Manufacturing order is not assigned to you.")
        allowed = ALLOWED_STAFF_TRANSITIONS.get(mfg.status, set())
        if to_status not in allowed:
            raise ManufacturingError(
                f"Transition '{mfg.status}' -> '{to_status}' is not permitted for ATELIER_STAFF."
            )
    elif actor.role == "ADMIN":
        if mfg.status == "ON_HOLD":
            if to_status not in ("MATERIAL_ALLOCATION", "IN_PRODUCTION", "CANCELLED"):
                raise ManufacturingError(f"Invalid resume target '{to_status}' from ON_HOLD.")
        else:
            allowed = ALLOWED_STAFF_TRANSITIONS.get(mfg.status, set()) | {"CANCELLED"}
            if to_status not in allowed:
                raise ManufacturingError(
                    f"Transition '{mfg.status}' -> '{to_status}' is not permitted."
                )
    else:
        raise ManufacturingAccessError("Insufficient role permissions.")

    now = _utcnow()
    prev = mfg.status
    mfg.previous_status = prev
    mfg.status = to_status
    mfg.updated_at = now

    if to_status == "IN_PRODUCTION" and not mfg.fabric_consumed and mfg.fabric_id and mfg.fabric_reserved_mm > 0:
        await session.execute(
            update(FormFabricMaterial)
            .where(
                FormFabricMaterial.id == mfg.fabric_id,
                FormFabricMaterial.reserved_meters_mm >= mfg.fabric_reserved_mm,
            )
            .values(reserved_meters_mm=FormFabricMaterial.reserved_meters_mm - mfg.fabric_reserved_mm)
        )
        mfg.fabric_consumed = True

    if to_status == "COMPLETED" and mfg.commission_id:
        comm = await session.scalar(
            select(BespokeCommission).where(BespokeCommission.id == mfg.commission_id)
        )
        if comm is not None:
            comm.status = "COMPLETED"
            comm.updated_at = now

    session.add(
        ManufacturingStageLog(
            manufacturing_order_id=mfg.id,
            from_status=prev,
            to_status=to_status,
            actor_id=actor.id,
            actor_role=actor.role,
            reason=reason.strip(),
            created_at=now,
        )
    )
    await session.commit()
    await session.refresh(mfg)
    return _serialize_mfg(mfg)


async def _release_unconsumed_fabric(session: AsyncSession, mfg: ManufacturingOrder) -> None:
    if not mfg.fabric_consumed and mfg.fabric_id and mfg.fabric_reserved_mm > 0:
        await session.execute(
            update(FormFabricMaterial)
            .where(
                FormFabricMaterial.id == mfg.fabric_id,
                FormFabricMaterial.reserved_meters_mm >= mfg.fabric_reserved_mm,
            )
            .values(
                reserved_meters_mm=FormFabricMaterial.reserved_meters_mm - mfg.fabric_reserved_mm,
                available_meters_mm=FormFabricMaterial.available_meters_mm + mfg.fabric_reserved_mm,
            )
        )
        mfg.fabric_reserved_mm = 0


async def cancel_manufacturing_order(
    session: AsyncSession,
    *,
    production_code: str,
    reason: str,
    actor: Customer,
) -> ManufacturingOrderOut:
    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    if mfg.status in TERMINAL_STATES:
        raise ManufacturingError(f"Order is already '{mfg.status}'.")

    if actor.role != "ADMIN":
        oi = await session.scalar(select(OrderItem).where(OrderItem.id == mfg.order_item_id))
        order = (
            await session.scalar(select(Order).where(Order.id == oi.order_id))
            if oi
            else None
        )
        if order is None or order.customer_id != actor.id:
            raise ManufacturingAccessError("Access denied.")
        if mfg.status not in PRE_ALLOCATION_CANCEL_STATES:
            raise ManufacturingAccessError(
                "Self-cancellation is only permitted before material allocation; contact an administrator."
            )

    now = _utcnow()
    prev = mfg.status
    await _release_unconsumed_fabric(session, mfg)
    mfg.previous_status = prev
    mfg.status = "CANCELLED"
    mfg.updated_at = now

    if mfg.commission_id:
        comm = await session.scalar(
            select(BespokeCommission).where(BespokeCommission.id == mfg.commission_id)
        )
        if comm is not None:
            comm.status = "CANCELLED"
            comm.updated_at = now

    session.add(
        ManufacturingStageLog(
            manufacturing_order_id=mfg.id,
            from_status=prev,
            to_status="CANCELLED",
            actor_id=actor.id,
            actor_role=actor.role,
            reason=reason.strip(),
            created_at=now,
        )
    )
    await session.commit()
    await session.refresh(mfg)
    return _serialize_mfg(mfg)


async def admin_assign_staff(
    session: AsyncSession,
    *,
    target_type: str,
    target_id_or_code: str,
    staff_id: str,
    admin_id: str,
    reason: str,
) -> dict[str, str]:
    staff = await session.scalar(select(Customer).where(Customer.id == staff_id))
    if staff is None or staff.role not in ("ATELIER_STAFF", "ADMIN"):
        raise ManufacturingError("Target staff user must have ATELIER_STAFF or ADMIN role.")

    if target_type == "MANUFACTURING_ORDER":
        mfg = await session.scalar(
            select(ManufacturingOrder).where(
                ManufacturingOrder.production_code == target_id_or_code.strip().upper()
            )
        )
        if mfg is None:
            raise ManufacturingError("Manufacturing order not found.")
        prev_staff = mfg.assigned_atelier_id
        mfg.assigned_atelier_id = staff_id
        target_id = mfg.id
    elif target_type == "BESPOKE_COMMISSION":
        comm = await session.scalar(
            select(BespokeCommission).where(BespokeCommission.id == target_id_or_code)
        )
        if comm is None:
            raise ManufacturingError("Bespoke commission not found.")
        prev_staff = comm.assigned_atelier_id
        comm.assigned_atelier_id = staff_id
        target_id = comm.id
    else:
        raise ManufacturingError("Unsupported assignment target_type.")

    session.add(
        AssignmentAuditLog(
            target_type=target_type,
            target_id=target_id,
            previous_staff_id=prev_staff,
            new_staff_id=staff_id,
            admin_id=admin_id,
            reason=reason.strip(),
            created_at=_utcnow(),
        )
    )
    await session.commit()
    return {"target_id": target_id, "assigned_atelier_id": staff_id}


async def admin_grant_measurement_access(
    session: AsyncSession,
    *,
    production_code: str,
    staff_id: str,
    admin_id: str,
    expires_hours: int,
) -> dict[str, Any]:
    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    if mfg.assigned_atelier_id != staff_id:
        raise ManufacturingError("Staff member must be assigned to this manufacturing order first.")

    expires_at = _utcnow() + timedelta(hours=expires_hours)
    grant = StaffMeasurementGrant(
        manufacturing_order_id=mfg.id,
        staff_id=staff_id,
        granted_by_admin_id=admin_id,
        expires_at=expires_at,
        is_revoked=False,
    )
    session.add(grant)
    await session.commit()
    await session.refresh(grant)
    return {
        "grant_id": grant.id,
        "manufacturing_order_id": mfg.id,
        "staff_id": staff_id,
        "expires_at": grant.expires_at.isoformat(),
    }


async def staff_read_order_measurements(
    session: AsyncSession,
    *,
    production_code: str,
    staff: Customer,
) -> dict[str, Any]:
    if staff.role != "ATELIER_STAFF":
        raise ManufacturingAccessError("Only assigned ATELIER_STAFF may read order measurements.")

    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    if mfg.assigned_atelier_id != staff.id:
        raise ManufacturingAccessError("Manufacturing order is not assigned to you.")
    if mfg.status in TERMINAL_STATES:
        raise ManufacturingAccessError("Measurement access ends when order is terminal.")

    now = _utcnow()
    grants = (
        await session.scalars(
            select(StaffMeasurementGrant).where(
                StaffMeasurementGrant.manufacturing_order_id == mfg.id,
                StaffMeasurementGrant.staff_id == staff.id,
                StaffMeasurementGrant.is_revoked.is_(False),
            )
        )
    ).all()
    valid_grant = next((g for g in grants if _as_utc(g.expires_at) > now), None)
    if valid_grant is None:
        raise ManufacturingAccessError("No active, unexpired measurement grant exists.")

    snap = await session.scalar(
        select(OrderMeasurementSnapshot).where(
            OrderMeasurementSnapshot.order_item_id == mfg.order_item_id
        )
    )
    if snap is None:
        raise ManufacturingError("No measurement snapshot exists for this order.")

    oi = await session.scalar(select(OrderItem).where(OrderItem.id == mfg.order_item_id))
    order = (
        await session.scalar(select(Order).where(Order.id == oi.order_id))
        if oi
        else None
    )

    measurements = decrypt_measurements(
        ciphertext=snap.encrypted_payload,
        nonce=snap.nonce,
        key_version=snap.key_version,
        payload_version=snap.payload_version,
        customer_id=mfg.order_item_id,
        profile_id=mfg.production_code,
    )
    session.add(
        MeasurementAccessLog(
            profile_id=snap.id,
            customer_id=order.customer_id if order and order.customer_id else "GUEST",
            actor_id=staff.id,
            actor_role=staff.role,
            action="STAFF_READ",
            reason=f"Staff accessed snapshot for {mfg.production_code}.",
            created_at=now,
        )
    )
    await session.commit()
    return {
        "production_code": mfg.production_code,
        "measurements": measurements,
    }


async def handle_bespoke_consent_revocation(
    session: AsyncSession, *, customer_id: str, actor_id: str
) -> None:
    """Cancel pre-allocation orders and place active allocated/production orders ON_HOLD."""
    orders = (
        await session.scalars(select(Order).where(Order.customer_id == customer_id))
    ).all()
    if not orders:
        return
    order_ids = [o.id for o in orders]
    items = (
        await session.scalars(select(OrderItem).where(OrderItem.order_id.in_(order_ids)))
    ).all()
    if not items:
        return
    item_ids = [i.id for i in items]
    mfgs = (
        await session.scalars(
            select(ManufacturingOrder).where(ManufacturingOrder.order_item_id.in_(item_ids))
        )
    ).all()
    now = _utcnow()
    for mfg in mfgs:
        if mfg.status in TERMINAL_STATES:
            continue
        prev = mfg.status
        if mfg.status in PRE_ALLOCATION_CANCEL_STATES:
            await _release_unconsumed_fabric(session, mfg)
            mfg.previous_status = prev
            mfg.status = "CANCELLED"
            target = "CANCELLED"
        else:
            mfg.previous_status = prev
            mfg.status = "ON_HOLD"
            target = "ON_HOLD"
        mfg.updated_at = now
        session.add(
            ManufacturingStageLog(
                manufacturing_order_id=mfg.id,
                from_status=prev,
                to_status=target,
                actor_id=actor_id,
                actor_role="CUSTOMER",
                reason="Customer revoked BESPOKE_PRODUCTION consent.",
                created_at=now,
            )
        )


async def list_atelier_manufacturing_orders(
    session: AsyncSession,
    *,
    actor: Customer,
    status_filter: str | None = None,
    assigned_filter: str | None = None,
    search: str | None = None,
) -> list[AtelierManufacturingSummaryOut]:
    """List manufacturing orders scoped by staff assignment or admin visibility."""
    if actor.role not in ("ATELIER_STAFF", "ADMIN"):
        raise ManufacturingAccessError("Atelier staff or admin role required.")

    stmt = select(ManufacturingOrder).order_by(ManufacturingOrder.updated_at.desc())
    if actor.role == "ATELIER_STAFF":
        stmt = stmt.where(ManufacturingOrder.assigned_atelier_id == actor.id)
    elif assigned_filter == "assigned":
        stmt = stmt.where(ManufacturingOrder.assigned_atelier_id.is_not(None))
    elif assigned_filter == "unassigned":
        stmt = stmt.where(ManufacturingOrder.assigned_atelier_id.is_(None))

    if status_filter:
        stmt = stmt.where(ManufacturingOrder.status == status_filter.strip().upper())

    mfgs = (await session.scalars(stmt)).all()
    if not mfgs:
        return []

    item_ids = [m.order_item_id for m in mfgs]
    comm_ids = [m.commission_id for m in mfgs if m.commission_id]

    items = (
        await session.scalars(select(OrderItem).where(OrderItem.id.in_(item_ids)))
    ).all()
    item_map = {i.id: i for i in items}

    order_ids = list({i.order_id for i in items})
    orders = (
        await session.scalars(select(Order).where(Order.id.in_(order_ids)))
    ).all() if order_ids else []
    order_map = {o.id: o for o in orders}

    snaps = (
        await session.scalars(
            select(OrderMeasurementSnapshot.order_item_id).where(
                OrderMeasurementSnapshot.order_item_id.in_(item_ids)
            )
        )
    ).all()
    snap_set = set(snaps)

    comm_map: dict[str, BespokeCommission] = {}
    if comm_ids:
        comms = (
            await session.scalars(
                select(BespokeCommission).where(BespokeCommission.id.in_(comm_ids))
            )
        ).all()
        comm_map = {c.id: c for c in comms}

    q = search.strip().lower() if search else ""
    results: list[AtelierManufacturingSummaryOut] = []
    for m in mfgs:
        oi = item_map.get(m.order_item_id)
        ord_row = order_map.get(oi.order_id) if oi else None
        comm = comm_map.get(m.commission_id) if m.commission_id else None
        order_num = ord_row.order_number if ord_row else "N/A"
        prod_name = oi.product_name if oi else "Form Garment"
        var_label = oi.variant_label if oi else ""
        if q:
            haystack = f"{m.production_code} {order_num} {prod_name} {comm.commission_number if comm else ''}".lower()
            if q not in haystack:
                continue
        results.append(
            AtelierManufacturingSummaryOut(
                id=m.id,
                production_code=m.production_code,
                order_number=order_num,
                order_item_id=m.order_item_id,
                product_name=prod_name,
                variant_label=var_label,
                fulfillment_mode=m.fulfillment_mode,
                status=m.status,
                previous_status=m.previous_status,
                assigned_atelier_id=m.assigned_atelier_id,
                commission_id=m.commission_id,
                commission_number=comm.commission_number if comm else None,
                has_measurement_snapshot=m.order_item_id in snap_set,
                created_at=m.created_at,
                updated_at=m.updated_at,
            )
        )
    return results


async def get_atelier_manufacturing_detail(
    session: AsyncSession,
    *,
    production_code: str,
    actor: Customer,
) -> AtelierManufacturingDetailOut:
    if actor.role not in ("ATELIER_STAFF", "ADMIN"):
        raise ManufacturingAccessError("Atelier staff or admin role required.")

    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    if actor.role == "ATELIER_STAFF" and mfg.assigned_atelier_id != actor.id:
        raise ManufacturingAccessError("Manufacturing order is not assigned to you.")

    oi = await session.scalar(select(OrderItem).where(OrderItem.id == mfg.order_item_id))
    ord_row = (
        await session.scalar(select(Order).where(Order.id == oi.order_id))
        if oi
        else None
    )
    comm = (
        await session.scalar(
            select(BespokeCommission).where(BespokeCommission.id == mfg.commission_id)
        )
        if mfg.commission_id
        else None
    )
    approved_rev_num: int | None = None
    if comm is not None:
        approval = await session.scalar(
            select(CustomerApproval)
            .where(CustomerApproval.commission_id == comm.id)
            .order_by(CustomerApproval.approved_at.desc())
        )
        if approval is not None:
            rev = await session.scalar(
                select(PatternRevision).where(
                    PatternRevision.id == approval.pattern_revision_id
                )
            )
            if rev is not None:
                approved_rev_num = rev.revision_number

    snap_exists = (
        await session.scalar(
            select(OrderMeasurementSnapshot.id).where(
                OrderMeasurementSnapshot.order_item_id == mfg.order_item_id
            )
        )
    ) is not None

    now = _utcnow()
    grants = (
        await session.scalars(
            select(StaffMeasurementGrant).where(
                StaffMeasurementGrant.manufacturing_order_id == mfg.id,
                StaffMeasurementGrant.staff_id == actor.id,
                StaffMeasurementGrant.is_revoked.is_(False),
            )
        )
    ).all()
    has_active_grant = any(_as_utc(g.expires_at) > now for g in grants)

    stage_logs = (
        await session.scalars(
            select(ManufacturingStageLog)
            .where(ManufacturingStageLog.manufacturing_order_id == mfg.id)
            .order_by(ManufacturingStageLog.created_at.desc())
        )
    ).all()
    assign_logs = (
        await session.scalars(
            select(AssignmentAuditLog)
            .where(AssignmentAuditLog.target_id == mfg.id)
            .order_by(AssignmentAuditLog.created_at.desc())
        )
    ).all()

    staff_candidates: list[StaffCandidateOut] = []
    if actor.role == "ADMIN":
        staff_rows = (
            await session.scalars(
                select(Customer)
                .where(Customer.role.in_(("ATELIER_STAFF", "ADMIN")))
                .order_by(Customer.first_name.asc())
            )
        ).all()
        staff_candidates = [
            StaffCandidateOut(
                id=s.id,
                first_name=s.first_name,
                last_name=s.last_name,
                email=s.email,
                role=s.role,
            )
            for s in staff_rows
        ]

    base = _serialize_mfg(mfg)
    return AtelierManufacturingDetailOut(
        **base.model_dump(),
        order_number=ord_row.order_number if ord_row else "N/A",
        product_name=oi.product_name if oi else "Form Garment",
        variant_label=oi.variant_label if oi else "",
        commission_number=comm.commission_number if comm else None,
        approved_revision_number=approved_rev_num,
        has_measurement_snapshot=snap_exists,
        has_active_measurement_grant=has_active_grant,
        stage_logs=[ManufacturingStageLogOut.model_validate(s) for s in stage_logs],
        assignment_logs=[AssignmentAuditLogOut.model_validate(a) for a in assign_logs],
        staff_candidates=staff_candidates,
    )


async def add_internal_production_note(
    session: AsyncSession,
    *,
    production_code: str,
    note: str,
    actor: Customer,
) -> AtelierManufacturingDetailOut:
    if actor.role not in ("ATELIER_STAFF", "ADMIN"):
        raise ManufacturingAccessError("Atelier staff or admin role required.")
    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    if actor.role == "ATELIER_STAFF" and mfg.assigned_atelier_id != actor.id:
        raise ManufacturingAccessError("Manufacturing order is not assigned to you.")

    now = _utcnow()
    entry = f"[{now.strftime('%Y-%m-%d %H:%M UTC')} | {actor.role}] {note.strip()}"
    mfg.instructions_text = (
        f"{mfg.instructions_text}\n{entry}".strip() if mfg.instructions_text else entry
    )
    mfg.updated_at = now
    await session.commit()
    return await get_atelier_manufacturing_detail(
        session, production_code=mfg.production_code, actor=actor
    )


async def release_staff_assignment(
    session: AsyncSession,
    *,
    production_code: str,
    actor: Customer,
    reason: str = "Released assignment",
) -> dict[str, str | None]:
    if actor.role not in ("ATELIER_STAFF", "ADMIN"):
        raise ManufacturingAccessError("Atelier staff or admin role required.")
    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    if actor.role == "ATELIER_STAFF" and mfg.assigned_atelier_id != actor.id:
        raise ManufacturingAccessError("Manufacturing order is not assigned to you.")

    prev_staff = mfg.assigned_atelier_id
    mfg.assigned_atelier_id = None
    mfg.updated_at = _utcnow()
    session.add(
        AssignmentAuditLog(
            target_type="MANUFACTURING_ORDER",
            target_id=mfg.id,
            previous_staff_id=prev_staff,
            new_staff_id="UNASSIGNED",
            admin_id=actor.id,
            reason=reason.strip() or "Released assignment",
            created_at=_utcnow(),
        )
    )
    await session.commit()
    return {"target_id": mfg.id, "assigned_atelier_id": None}


async def admin_revoke_measurement_grant(
    session: AsyncSession,
    *,
    production_code: str,
    grant_id: str,
) -> dict[str, str]:
    mfg = await session.scalar(
        select(ManufacturingOrder).where(
            ManufacturingOrder.production_code == production_code.strip().upper()
        )
    )
    if mfg is None:
        raise ManufacturingError("Manufacturing order not found.")
    grant = await session.scalar(
        select(StaffMeasurementGrant).where(
            StaffMeasurementGrant.id == grant_id,
            StaffMeasurementGrant.manufacturing_order_id == mfg.id,
        )
    )
    if grant is None:
        raise ManufacturingError("Measurement grant not found.")
    grant.is_revoked = True
    await session.commit()
    return {"grant_id": grant.id, "status": "REVOKED"}
