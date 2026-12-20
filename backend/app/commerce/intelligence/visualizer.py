"""AI Outfit Visualizer composition, governed image generation, persistence, and private media service."""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.intelligence.contracts import AutonomyLevel
from app.commerce.intelligence.gateway import (
    GatewayNotFoundError,
    GatewayPermissionError,
    TaskGateway,
)
from app.commerce.intelligence.image_gen import (
    ImageGenerationProvider,
    ImageProviderError,
    get_image_generation_provider,
)
from app.commerce.intelligence.registry import build_default_registry
from app.commerce.models import (
    AgentExecutionTraceModel,
    Customer,
    OutfitVisualizationModel,
    Product,
    StylistOutfitRecordModel,
)
from app.commerce.schemas.stylist import StylistOutfitOut
from app.commerce.schemas.visualizer import (
    VisualizerComposeIn,
    VisualizerComposeOut,
    VisualizerGenerateIn,
    VisualizerOut,
    VisualizerResolvedItemOut,
)
from app.commerce.services.wardrobe_service import get_wardrobe_item

VISUALIZER_UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads" / "visualizer_media"

VISUALIZATION_DISCLOSURE = (
    "Editorial outfit visualisation for styling reference only. "
    "Not a guaranteed physical fit, fabric simulation, or authentic product photograph."
)


class VisualizerError(Exception):
    """Base Outfit Visualizer error."""


class VisualizerValidationError(VisualizerError):
    """Raised when no valid items are provided or references are invalid."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _serialize_viz(row: OutfitVisualizationModel) -> VisualizerOut:
    items = [
        VisualizerResolvedItemOut.model_validate(x)
        for x in json.loads(row.resolved_items_json or "[]")
    ]
    img_url = (
        f"/api/v1/intelligence/visualizer/{row.id}/image"
        if row.storage_path and row.is_ai_generated
        else None
    )
    return VisualizerOut(
        id=row.id,
        customer_id=row.customer_id,
        trace_id=row.trace_id,
        stylist_outfit_id=row.stylist_outfit_id,
        title=row.title,
        scene=row.scene,
        visual_style=row.visual_style,
        resolved_items=items,
        prompt_text=row.prompt_text,
        provider_name=row.provider_name,
        model_name=row.model_name,
        generation_status=row.generation_status,  # type: ignore[arg-type]
        is_ai_generated=row.is_ai_generated,
        generated_image_url=img_url,
        disclosure=VISUALIZATION_DISCLOSURE,
        is_saved=row.is_saved,
        error_message=row.error_message,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def compose_outfit(
    session: AsyncSession,
    customer: Customer,
    payload: VisualizerComposeIn,
) -> tuple[VisualizerComposeOut, list[str], list[str]]:
    product_ids = list(dict.fromkeys(p.strip() for p in payload.product_ids if p.strip()))
    wardrobe_ids = list(dict.fromkeys(w.strip() for w in payload.wardrobe_item_ids if w.strip()))

    # If a Personal Stylist outfit is referenced, resolve its owned & recommended items
    if payload.stylist_outfit_id:
        stylist_rec = await session.scalar(
            select(StylistOutfitRecordModel).where(
                StylistOutfitRecordModel.id == payload.stylist_outfit_id
            )
        )
        if stylist_rec is None:
            raise GatewayNotFoundError("Stylist outfit not found.")
        if stylist_rec.customer_id != customer.id:
            raise GatewayPermissionError("Cannot visualise another customer's stylist outfit.")
        parsed = StylistOutfitOut.model_validate(json.loads(stylist_rec.outfit_json))
        for slot in (parsed.top, parsed.bottom, parsed.footwear, parsed.outerwear, *parsed.accessories):
            if slot and slot.status == "OWNED" and slot.wardrobe_item_id:
                if slot.wardrobe_item_id not in wardrobe_ids:
                    wardrobe_ids.append(slot.wardrobe_item_id)
        for rec_prod in parsed.recommended_products:
            if rec_prod.product_id not in product_ids:
                product_ids.append(rec_prod.product_id)

    if not product_ids and not wardrobe_ids:
        raise VisualizerValidationError("Select at least one AUREN product or wardrobe item.")

    resolved: list[VisualizerResolvedItemOut] = []

    # 1. Resolve customer's owned Digital Wardrobe items (enforcing ownership)
    for wid in wardrobe_ids:
        w_item = await get_wardrobe_item(session, customer, wid)
        img_url = (
            f"/api/commerce{w_item.images[0].url.replace('/api/v1', '')}"
            if w_item.images
            else w_item.product_image_path
        )
        resolved.append(
            VisualizerResolvedItemOut(
                source="WARDROBE",
                item_id=w_item.id,
                slug=w_item.product_slug,
                name=w_item.name,
                category=w_item.category,
                colors=w_item.attributes.dominant_colors,
                image_url=img_url,
                is_purchasable=None,
            )
        )

    # 2. Resolve authoritative AUREN catalogue products
    if product_ids:
        prods = (
            await session.scalars(
                select(Product)
                .options(selectinload(Product.category), selectinload(Product.images), selectinload(Product.variants))
                .where(Product.id.in_(product_ids), Product.is_active.is_(True))
            )
        ).unique().all()
        by_id = {p.id: p for p in prods}
        for pid in product_ids:
            prod = by_id.get(pid)
            if prod is None:
                raise VisualizerValidationError(f"Invalid or inactive product reference: {pid}")
            prim = sorted(prod.images, key=lambda x: (not x.is_primary, x.id))
            colors = list(dict.fromkeys(v.color_name for v in prod.variants if v.color_name))
            in_stock = any(v.is_active and v.stock_quantity > 0 for v in prod.variants)
            resolved.append(
                VisualizerResolvedItemOut(
                    source="CATALOGUE",
                    item_id=prod.id,
                    slug=prod.slug,
                    name=prod.name,
                    category=prod.category.name if prod.category else "Catalogue",
                    colors=colors[:3],
                    image_url=prim[0].image_path if prim else None,
                    is_purchasable=(prod.approval_status == "APPROVED" and in_stock),
                )
            )

    item_descriptions = "; ".join(
        f"{it.name} ({it.category}{', ' + '/'.join(it.colors) if it.colors else ''})"
        for it in resolved
    )
    prompt_text = (
        f"AUREN editorial menswear flat-lay and full-look outfit composition in a {payload.scene} setting, "
        f"{payload.visual_style} styling, warm neutral stone-ivory palette (#F7F6F3 / #EAE8E2), "
        f"soft architectural studio lighting, 3:4 portrait framing, featuring: {item_descriptions}. "
        f"No text, no watermarks."
    )

    return (
        VisualizerComposeOut(
            title=payload.title.strip(),
            scene=payload.scene.strip(),
            visual_style=payload.visual_style.strip(),
            resolved_items=resolved,
            prompt_text=prompt_text,
            disclosure=VISUALIZATION_DISCLOSURE,
        ),
        product_ids,
        wardrobe_ids,
    )


async def generate_outfit_visualization(
    session: AsyncSession,
    customer: Customer,
    payload: VisualizerGenerateIn,
    *,
    provider: ImageGenerationProvider | None = None,
) -> VisualizerOut:
    t0 = time.monotonic()
    registry = build_default_registry()
    gateway = TaskGateway(registry)
    context = await gateway.build_context(session, customer=customer)
    cap = gateway.authorize_agent(context, "outfit_visualizer")
    gateway.authorize_autonomy(context, cap, AutonomyLevel.ADVISORY)
    gateway.authorize_tool(context, cap, "compose_outfit")
    gateway.authorize_tool(context, cap, "generate_outfit_visual")

    if payload.idempotency_key:
        existing = await session.scalar(
            select(OutfitVisualizationModel).where(
                OutfitVisualizationModel.idempotency_key == payload.idempotency_key,
                OutfitVisualizationModel.is_deleted.is_(False),
            )
        )
        if existing is not None:
            if existing.customer_id != customer.id:
                raise GatewayPermissionError("Idempotency key belongs to another customer.")
            return _serialize_viz(existing)

    composed, product_ids, wardrobe_ids = await compose_outfit(session, customer, payload)
    active_provider = provider or get_image_generation_provider()

    viz_id = str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    now = _utcnow()
    idem = payload.idempotency_key or f"viz-{viz_id}"

    gen_status = "GENERATED"
    is_ai = True
    provider_name = "gemini_imagen"
    model_name = "imagen-3.0-generate-002"
    storage_path: str | None = None
    mime_type: str | None = None
    err_msg: str | None = None

    try:
        res = await active_provider.generate_image(
            prompt=composed.prompt_text, timeout_seconds=12.0
        )
        provider_name = res.provider_name
        model_name = res.model_name
        mime_type = res.mime_type
        cust_dir = VISUALIZER_UPLOAD_DIR / customer.id
        cust_dir.mkdir(parents=True, exist_ok=True)
        out_file = cust_dir / f"{viz_id}.png"
        out_file.write_bytes(res.image_bytes)
        storage_path = str(out_file)
    except ImageProviderError as exc:
        gen_status = "FALLBACK_COMPOSITION"
        is_ai = False
        provider_name = "deterministic_composition"
        model_name = ""
        err_msg = str(exc)

    latency_ms = int((time.monotonic() - t0) * 1000)
    session.add(
        AgentExecutionTraceModel(
            id=trace_id,
            task_id=str(uuid.uuid4()),
            customer_id=customer.id,
            session_id=None,
            agent_name="outfit_visualizer",
            intent="outfit_visualization",
            autonomy_level=int(AutonomyLevel.ADVISORY),
            status="SUCCESS" if is_ai else "PARTIAL_FAILURE",
            latency_ms=latency_ms,
            prompt_tokens=0,
            completion_tokens=0,
            tool_calls_json=json.dumps(["compose_outfit", "generate_outfit_visual"]),
            error_message=err_msg,
            created_at=now,
        )
    )
    await session.flush()

    row = OutfitVisualizationModel(
        id=viz_id,
        customer_id=customer.id,
        trace_id=trace_id,
        stylist_outfit_id=payload.stylist_outfit_id,
        title=composed.title,
        scene=composed.scene,
        visual_style=composed.visual_style,
        product_ids_json=json.dumps(product_ids),
        wardrobe_item_ids_json=json.dumps(wardrobe_ids),
        resolved_items_json=json.dumps([it.model_dump() for it in composed.resolved_items]),
        prompt_text=composed.prompt_text,
        provider_name=provider_name,
        model_name=model_name,
        generation_status=gen_status,
        is_ai_generated=is_ai,
        storage_path=storage_path,
        mime_type=mime_type,
        idempotency_key=idem,
        is_saved=False,
        is_deleted=False,
        error_message=err_msg,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return _serialize_viz(row)


async def _load_viz_for_customer(
    session: AsyncSession, visualization_id: str, customer_id: str
) -> OutfitVisualizationModel:
    row = await session.scalar(
        select(OutfitVisualizationModel).where(
            OutfitVisualizationModel.id == visualization_id,
            OutfitVisualizationModel.is_deleted.is_(False),
        )
    )
    if row is None:
        raise GatewayNotFoundError("Visualisation not found.")
    if row.customer_id != customer_id:
        raise GatewayPermissionError("Access denied: visualisation belongs to another customer.")
    return row


async def list_visualizations(
    session: AsyncSession, customer: Customer
) -> list[VisualizerOut]:
    rows = (
        await session.scalars(
            select(OutfitVisualizationModel)
            .where(
                OutfitVisualizationModel.customer_id == customer.id,
                OutfitVisualizationModel.is_deleted.is_(False),
            )
            .order_by(OutfitVisualizationModel.created_at.desc())
        )
    ).all()
    return [_serialize_viz(r) for r in rows]


async def get_visualization(
    session: AsyncSession, customer: Customer, visualization_id: str
) -> VisualizerOut:
    row = await _load_viz_for_customer(session, visualization_id, customer.id)
    return _serialize_viz(row)


async def save_visualization(
    session: AsyncSession, customer: Customer, visualization_id: str
) -> VisualizerOut:
    row = await _load_viz_for_customer(session, visualization_id, customer.id)
    row.is_saved = True
    row.updated_at = _utcnow()
    await session.commit()
    await session.refresh(row)
    return _serialize_viz(row)


async def delete_visualization(
    session: AsyncSession, customer: Customer, visualization_id: str
) -> None:
    row = await _load_viz_for_customer(session, visualization_id, customer.id)
    row.is_deleted = True
    row.updated_at = _utcnow()
    if row.storage_path:
        try:
            p = Path(row.storage_path)
            if p.is_file():
                p.unlink()
        except OSError:
            pass
    await session.commit()


async def get_visualization_image_file(
    session: AsyncSession, customer: Customer, visualization_id: str
) -> tuple[Path, str]:
    row = await _load_viz_for_customer(session, visualization_id, customer.id)
    if not row.storage_path:
        raise GatewayNotFoundError("No generated image file stored for this visualisation.")
    p = Path(row.storage_path)
    if not p.is_file():
        raise GatewayNotFoundError("Generated image file missing from private storage.")
    return p, (row.mime_type or "image/png")
