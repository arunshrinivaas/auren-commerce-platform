"""Persistent, approval-bound Autonomous Commerce Workflow Engine (Milestone 14.5)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.intelligence.care import CareConsentRequiredError, create_care_reminder
from app.commerce.intelligence.contracts import AutonomyLevel, canonical_payload_hash
from app.commerce.intelligence.gateway import (
    GatewayConflictError,
    GatewayNotFoundError,
    GatewayPermissionError,
    TaskGateway,
)
from app.commerce.intelligence.registry import build_default_registry
from app.commerce.intelligence.stylist import (
    generate_stylist_recommendations,
    save_stylist_outfit,
)
from app.commerce.intelligence.visualizer import generate_outfit_visualization
from app.commerce.models import (
    AgentExecutionTraceModel,
    CommerceWorkflowModel,
    CommerceWorkflowStepModel,
    Customer,
    Product,
)
from app.commerce.schemas.care import CareReminderCreateIn
from app.commerce.schemas.stylist import StylistRecommendIn
from app.commerce.schemas.visualizer import VisualizerGenerateIn
from app.commerce.schemas.workflow import (
    WorkflowApproveIn,
    WorkflowCreateIn,
    WorkflowOut,
    WorkflowRejectIn,
    WorkflowStepOut,
)
from app.commerce.services.commerce_intelligence_service import (
    complete_look_intelligence,
    discover_commerce_products,
    get_post_purchase_insights,
)
from app.commerce.services.personalisation_service import get_preference_profile
from app.commerce.services.wardrobe_service import WardrobeValidationError
from app.commerce.services.wishlist_service import (
    add_item_to_collection,
    create_collection,
)

StepOverrideFn = Callable[[CommerceWorkflowStepModel, dict[str, Any]], Awaitable[dict[str, Any]]]


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _to_workflow_out(wf: CommerceWorkflowModel) -> WorkflowOut:
    try:
        plan_payload = json.loads(wf.plan_payload_json)
    except Exception:
        plan_payload = {}
    steps_out = []
    for st in sorted(wf.steps, key=lambda s: s.step_index):
        res_dict = None
        if st.result_json:
            try:
                res_dict = json.loads(st.result_json)
            except Exception:
                res_dict = None
        steps_out.append(
            WorkflowStepOut(
                id=st.id,
                step_index=st.step_index,
                step_key=st.step_key,
                title=st.title,
                requires_approval=st.requires_approval,
                status=st.status,
                attempts=st.attempts,
                result=res_dict,
                error_message=st.error_message,
            )
        )
    return WorkflowOut(
        id=wf.id,
        workflow_type=wf.workflow_type,
        status=wf.status,
        goal_prompt=wf.goal_prompt,
        plan_summary=wf.plan_summary,
        plan_payload=plan_payload,
        payload_hash=wf.payload_hash,
        proposal_id=wf.proposal_id,
        expires_at=wf.expires_at,
        error_message=wf.error_message,
        steps=steps_out,
        created_at=wf.created_at,
        updated_at=wf.updated_at,
    )


async def _load_owned_workflow(
    session: AsyncSession, customer: Customer, workflow_id: str
) -> CommerceWorkflowModel:
    wf = await session.scalar(
        select(CommerceWorkflowModel)
        .options(selectinload(CommerceWorkflowModel.steps))
        .where(CommerceWorkflowModel.id == workflow_id)
    )
    if wf is None:
        raise GatewayNotFoundError("Workflow not found.")
    if wf.customer_id != customer.id:
        raise GatewayPermissionError("Cannot access another customer's workflow.")
    return wf


async def create_workflow(
    session: AsyncSession, customer: Customer, payload: WorkflowCreateIn
) -> WorkflowOut:
    if payload.idempotency_key:
        existing = await session.scalar(
            select(CommerceWorkflowModel)
            .options(selectinload(CommerceWorkflowModel.steps))
            .where(
                CommerceWorkflowModel.customer_id == customer.id,
                CommerceWorkflowModel.idempotency_key == payload.idempotency_key,
            )
        )
        if existing is not None:
            return _to_workflow_out(existing)

    now = datetime.now(timezone.utc)
    wf_id = str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    registry = build_default_registry()
    gateway = TaskGateway(registry)

    session.add(
        AgentExecutionTraceModel(
            id=trace_id,
            task_id=str(uuid.uuid4()),
            customer_id=customer.id,
            session_id=None,
            agent_name="auren_intelligence_orchestrator",
            intent=f"workflow_{payload.workflow_type.lower()}",
            autonomy_level=int(AutonomyLevel.PREPARED_ACTION),
            status="SUCCESS",
            latency_ms=0,
            prompt_tokens=0,
            completion_tokens=0,
            tool_calls_json=json.dumps([payload.workflow_type]),
            error_message=None,
            created_at=now,
        )
    )
    await session.flush()

    plan_payload: dict[str, Any] = {"workflow_type": payload.workflow_type}
    plan_summary = ""
    steps: list[CommerceWorkflowStepModel] = []

    if payload.workflow_type == "SHOPPING_LIST":
        disc = await discover_commerce_products(
            session,
            customer,
            mode="occasion" if payload.occasion else "cross_category",
            occasion=payload.occasion,
            max_price_inr=payload.budget_max_inr,
            limit=3,
        )
        # Keep cumulative total within budget if budget_max_inr specified
        chosen = []
        running_paise = 0
        budget_cap = (
            payload.budget_max_inr * 100
            if payload.budget_max_inr is not None
            else None
        )
        for item in disc.items:
            if budget_cap is None or (running_paise + item.price_paise <= budget_cap):
                chosen.append(item.model_dump())
                running_paise += item.price_paise

        col_name = payload.collection_name or "AUREN Curated Shopping List"
        plan_payload.update(
            {
                "collection_name": col_name,
                "items": chosen,
                "total_paise": running_paise,
            }
        )
        plan_summary = (
            f"Prepared a {len(chosen)}-item shopping list ('{col_name}') totalling ₹{running_paise // 100:,}. "
            "Approve to save this list to your Wishlist collections (Cart will not be modified)."
        )
        steps = [
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=0,
                step_key="discover_shopping_list",
                title="Discover compatible purchasable items within budget",
                requires_approval=False,
                status="COMPLETED",
                attempts=1,
                result_json=json.dumps({"item_count": len(chosen), "total_paise": running_paise}),
                updated_at=now,
            ),
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=1,
                step_key="save_shopping_list",
                title=f"Save shopping list '{col_name}' to Wishlist",
                requires_approval=True,
                status="PENDING",
                attempts=0,
                updated_at=now,
            ),
        ]

    elif payload.workflow_type == "OUTFIT_PLANNING":
        sty = await generate_stylist_recommendations(
            session,
            customer,
            StylistRecommendIn(
                prompt=payload.goal_prompt,
                occasion=payload.occasion,
                budget_max_inr=payload.budget_max_inr,
            ),
        )
        outfit_ids = [o.outfit_id for o in sty.outfits[:3]]
        outfit_names = [o.name for o in sty.outfits[:3]]
        plan_payload.update(
            {"outfit_ids": outfit_ids, "outfit_names": outfit_names}
        )
        plan_summary = (
            f"Planned {len(outfit_ids)} wardrobe-aware outfits ({', '.join(outfit_names)}). "
            "Approve to save eligible outfits to your Digital Wardrobe."
        )
        steps = [
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=0,
                step_key="plan_wardrobe_outfits",
                title="Generate wardrobe-first outfit combinations",
                requires_approval=False,
                status="COMPLETED",
                attempts=1,
                result_json=json.dumps({"outfit_count": len(outfit_ids)}),
                updated_at=now,
            ),
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=1,
                step_key="save_outfits",
                title="Save approved outfits to Digital Wardrobe",
                requires_approval=True,
                status="PENDING",
                attempts=0,
                updated_at=now,
            ),
        ]

    elif payload.workflow_type == "CARE_REMINDER_PLAN":
        ppi = await get_post_purchase_insights(session, customer)
        target_prod_id = payload.product_id
        if not target_prod_id:
            prod = await session.scalar(
                select(Product)
                .where(Product.is_active.is_(True), Product.approval_status == "APPROVED")
                .limit(1)
            )
            target_prod_id = prod.id if prod else None
        sched_dt = payload.scheduled_for or (now + timedelta(days=7))
        plan_payload.update(
            {
                "product_id": target_prod_id,
                "title": f"Care check: {payload.goal_prompt[:80]}",
                "scheduled_for": sched_dt.isoformat(),
                "timezone": payload.timezone,
                "replenishment_count": len(ppi.replenishment_candidates),
            }
        )
        plan_summary = (
            "Prepared a post-purchase care reminder schedule and replenishment check. "
            "Approve to schedule the reminder (requires CARE_REMINDERS consent)."
        )
        steps = [
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=0,
                step_key="inspect_care_eligibility",
                title="Verify purchase and replenishment eligibility",
                requires_approval=False,
                status="COMPLETED",
                attempts=1,
                result_json=json.dumps({"replenishment_count": len(ppi.replenishment_candidates)}),
                updated_at=now,
            ),
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=1,
                step_key="schedule_care_reminder",
                title="Schedule customer-consented care reminder",
                requires_approval=True,
                status="PENDING",
                attempts=0,
                updated_at=now,
            ),
        ]

    else:  # PERSONAL_SHOPPING
        pref = await get_preference_profile(session, customer)
        anchor_id = payload.product_id
        if not anchor_id:
            prod = await session.scalar(
                select(Product)
                .where(Product.is_active.is_(True), Product.approval_status == "APPROVED")
                .limit(1)
            )
            anchor_id = prod.id if prod else ""
        look = await complete_look_intelligence(
            session,
            customer,
            anchor_product_id=anchor_id,
            max_price_inr=payload.budget_max_inr,
            limit=3,
        )
        items_data = [i.model_dump() for i in look.items]
        plan_payload.update(
            {
                "anchor_product_id": anchor_id,
                "collection_name": payload.collection_name or "Personal Shopping Look",
                "items": items_data,
                "preferred_categories": pref.preferred_categories,
            }
        )
        plan_summary = (
            f"Curated a {len(items_data)}-piece personal shopping look around {look.anchor_product_name}. "
            "Approve to save pieces to Wishlist and generate a look visualisation."
        )
        steps = [
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=0,
                step_key="curate_personal_look",
                title="Curate compatible outfit from preferences and wardrobe",
                requires_approval=False,
                status="COMPLETED",
                attempts=1,
                result_json=json.dumps({"item_count": len(items_data)}),
                updated_at=now,
            ),
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=1,
                step_key="save_shopping_list",
                title="Save curated pieces to Wishlist",
                requires_approval=True,
                status="PENDING",
                attempts=0,
                updated_at=now,
            ),
            CommerceWorkflowStepModel(
                id=str(uuid.uuid4()),
                workflow_id=wf_id,
                step_index=2,
                step_key="visualise_personal_look",
                title="Generate outfit visualisation",
                requires_approval=True,
                status="PENDING",
                attempts=0,
                updated_at=now,
            ),
        ]

    payload_hash = canonical_payload_hash(plan_payload)
    expires_at = now + timedelta(minutes=payload.ttl_minutes)
    prop = await gateway.create_proposal(
        session,
        trace_id=trace_id,
        customer_id=customer.id,
        action_type=f"WORKFLOW_{payload.workflow_type}",
        autonomy_level=AutonomyLevel.PREPARED_ACTION,
        payload=plan_payload,
        idempotency_key=f"wf-prop-{wf_id}",
        ttl_minutes=payload.ttl_minutes,
    )

    wf = CommerceWorkflowModel(
        id=wf_id,
        customer_id=customer.id,
        workflow_type=payload.workflow_type,
        status="AWAITING_APPROVAL",
        goal_prompt=payload.goal_prompt,
        plan_summary=plan_summary,
        plan_payload_json=json.dumps(plan_payload, sort_keys=True),
        payload_hash=prop.payload_hash,
        proposal_id=prop.proposal_id,
        idempotency_key=payload.idempotency_key,
        expires_at=expires_at,
        created_at=now,
        updated_at=now,
        steps=steps,
    )
    session.add(wf)
    await session.commit()
    return await get_workflow(session, customer, wf_id)


async def list_workflows(
    session: AsyncSession, customer: Customer
) -> list[WorkflowOut]:
    rows = (
        await session.scalars(
            select(CommerceWorkflowModel)
            .options(selectinload(CommerceWorkflowModel.steps))
            .where(CommerceWorkflowModel.customer_id == customer.id)
            .order_by(CommerceWorkflowModel.created_at.desc())
            .limit(30)
        )
    ).all()
    return [_to_workflow_out(r) for r in rows]


async def get_workflow(
    session: AsyncSession, customer: Customer, workflow_id: str
) -> WorkflowOut:
    wf = await _load_owned_workflow(session, customer, workflow_id)
    return _to_workflow_out(wf)


async def _execute_step(
    session: AsyncSession,
    customer: Customer,
    wf: CommerceWorkflowModel,
    step: CommerceWorkflowStepModel,
    plan: dict[str, Any],
    override: StepOverrideFn | None = None,
) -> dict[str, Any]:
    if override is not None:
        return await override(step, plan)

    if step.step_key == "save_shopping_list":
        base_name = str(plan.get("collection_name") or "AUREN Shopping List")
        col_out, _ = await create_collection(
            session,
            customer_id=customer.id,
            guest_token=None,
            name=f"{base_name} ({wf.id[:6]})",
        )
        added = 0
        for item in plan.get("items", []):
            await add_item_to_collection(
                session,
                customer_id=customer.id,
                guest_token=None,
                product_id=str(item["product_id"]),
                collection_id=col_out.id,
            )
            added += 1
        return {"collection_id": col_out.id, "items_saved": added}

    if step.step_key == "save_outfits":
        saved_ids: list[str] = []
        for oid in plan.get("outfit_ids", []):
            try:
                out = await save_stylist_outfit(session, customer, str(oid))
                saved_ids.append(out.wardrobe_outfit_id)
            except WardrobeValidationError:
                # Outfits without owned items cannot be saved to wardrobe; skip gracefully
                continue
        return {"saved_wardrobe_outfit_ids": saved_ids}

    if step.step_key == "schedule_care_reminder":
        prod_id = plan.get("product_id")
        if not prod_id:
            raise ValueError("No product_id available for care reminder.")
        try:
            rem = await create_care_reminder(
                session,
                customer,
                CareReminderCreateIn(
                    product_id=str(prod_id),
                    title=str(plan.get("title") or "Care Reminder"),
                    scheduled_for=datetime.fromisoformat(str(plan["scheduled_for"])),
                    timezone=str(plan.get("timezone") or "Asia/Kolkata"),
                    idempotency_key=f"wf-rem-{wf.id}",
                ),
            )
            return {"reminder_id": rem.id, "delivery_status": rem.delivery_status}
        except CareConsentRequiredError as exc:
            raise GatewayPermissionError(str(exc)) from exc

    if step.step_key == "visualise_personal_look":
        p_ids = [str(i["product_id"]) for i in plan.get("items", [])[:3]]
        anchor_id = plan.get("anchor_product_id")
        if anchor_id and anchor_id not in p_ids:
            p_ids.insert(0, str(anchor_id))
        viz = await generate_outfit_visualization(
            session,
            customer,
            VisualizerGenerateIn(
                title=str(plan.get("collection_name") or "Personal Shopping Look"),
                product_ids=p_ids[:4],
                scene="Warm Stone Studio",
                visual_style="Editorial Minimal",
                idempotency_key=f"wf-viz-{wf.id}",
            ),
        )
        return {"visualization_id": viz.id, "status": viz.generation_status}

    return {"status": "no_op"}


async def _run_pending_steps(
    session: AsyncSession,
    customer: Customer,
    wf: CommerceWorkflowModel,
    step_executor_override: StepOverrideFn | None = None,
) -> WorkflowOut:
    registry = build_default_registry()
    gateway = TaskGateway(registry)
    plan = json.loads(wf.plan_payload_json or "{}")
    wf.status = "EXECUTING"
    await session.flush()

    any_failed = False
    any_succeeded = False

    for step in sorted(wf.steps, key=lambda s: s.step_index):
        if step.status == "COMPLETED":
            any_succeeded = True
            continue

        step_succeeded = False
        last_err = ""
        while step.attempts <= wf.max_retries and not step_succeeded:
            step.attempts += 1
            step.status = "RUNNING"
            try:
                res = await gateway.run_with_deadline(
                    _execute_step(
                        session, customer, wf, step, plan, step_executor_override
                    ),
                    float(wf.deadline_seconds),
                )
                step.status = "COMPLETED"
                step.result_json = json.dumps(res)
                step.error_message = None
                step_succeeded = True
                any_succeeded = True
            except Exception as exc:
                last_err = str(exc)
                step.error_message = last_err
                if isinstance(exc, GatewayPermissionError):
                    break  # Do not retry permission/consent errors

        if not step_succeeded:
            step.status = "FAILED"
            any_failed = True
            wf.error_message = last_err

    if any_failed and any_succeeded:
        wf.status = "PARTIALLY_COMPLETED"
    elif any_failed:
        wf.status = "FAILED"
    else:
        wf.status = "COMPLETED"
        wf.error_message = None

    wf.updated_at = datetime.now(timezone.utc)
    await session.commit()
    return await get_workflow(session, customer, wf.id)


async def approve_and_execute_workflow(
    session: AsyncSession,
    customer: Customer,
    workflow_id: str,
    payload: WorkflowApproveIn,
    step_executor_override: StepOverrideFn | None = None,
) -> WorkflowOut:
    wf = await _load_owned_workflow(session, customer, workflow_id)
    if wf.status != "AWAITING_APPROVAL":
        raise GatewayConflictError(
            f"Workflow cannot be approved from state '{wf.status}'."
        )

    now = datetime.now(timezone.utc)
    if _ensure_utc(wf.expires_at) < now:
        wf.status = "EXPIRED"
        wf.updated_at = now
        await session.commit()
        raise GatewayConflictError("Workflow approval window has expired.")

    if payload.expected_payload_hash != wf.payload_hash:
        raise GatewayConflictError(
            "Workflow payload hash mismatch; approval invalidated."
        )

    if wf.proposal_id:
        registry = build_default_registry()
        gateway = TaskGateway(registry)
        await gateway.record_approval(
            session,
            proposal_id=wf.proposal_id,
            customer_id=customer.id,
            decision="APPROVED",
            expected_payload_hash=payload.expected_payload_hash,
            notes=payload.notes,
        )

    wf.status = "APPROVED"
    await session.flush()
    return await _run_pending_steps(session, customer, wf, step_executor_override)


async def resume_workflow(
    session: AsyncSession,
    customer: Customer,
    workflow_id: str,
    step_executor_override: StepOverrideFn | None = None,
) -> WorkflowOut:
    wf = await _load_owned_workflow(session, customer, workflow_id)
    if wf.status not in ("APPROVED", "PARTIALLY_COMPLETED", "FAILED"):
        raise GatewayConflictError(
            f"Workflow in state '{wf.status}' cannot be resumed."
        )
    for st in wf.steps:
        if st.status == "FAILED":
            st.attempts = 0
    return await _run_pending_steps(session, customer, wf, step_executor_override)


async def reject_workflow(
    session: AsyncSession,
    customer: Customer,
    workflow_id: str,
    payload: WorkflowRejectIn,
) -> WorkflowOut:
    wf = await _load_owned_workflow(session, customer, workflow_id)
    if wf.status != "AWAITING_APPROVAL":
        raise GatewayConflictError(
            f"Workflow cannot be rejected from state '{wf.status}'."
        )
    if wf.proposal_id:
        registry = build_default_registry()
        gateway = TaskGateway(registry)
        await gateway.record_approval(
            session,
            proposal_id=wf.proposal_id,
            customer_id=customer.id,
            decision="REJECTED",
            expected_payload_hash=wf.payload_hash,
            notes=payload.notes,
        )
    wf.status = "REJECTED"
    wf.updated_at = datetime.now(timezone.utc)
    await session.commit()
    return await get_workflow(session, customer, wf.id)


async def cancel_workflow(
    session: AsyncSession, customer: Customer, workflow_id: str
) -> WorkflowOut:
    wf = await _load_owned_workflow(session, customer, workflow_id)
    if wf.status in ("COMPLETED", "CANCELLED", "REJECTED", "EXPIRED"):
        raise GatewayConflictError(
            f"Workflow in terminal state '{wf.status}' cannot be cancelled."
        )
    wf.status = "CANCELLED"
    wf.updated_at = datetime.now(timezone.utc)
    await session.commit()
    return await get_workflow(session, customer, wf.id)
