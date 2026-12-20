"""Read-only AUREN Shopping Concierge API endpoints with bounded memory & consented preferences."""

import json

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer, RagChunk, RagDocument
from app.commerce.rag.concierge import run_concierge_turn
from app.commerce.rag.indexer import reindex_rag_knowledge_base
from app.commerce.rag.memory import (
    MAX_HISTORY_TURNS,
    _parse_memory,
    delete_customer_preferences,
    get_customer_preferences,
    get_or_create_concierge_session,
    upsert_customer_preferences,
    validate_concierge_token,
)
from app.commerce.routers.deps import (
    get_concierge_session_token,
    get_current_customer,
    get_optional_customer,
    require_roles,
)
from app.commerce.schemas.concierge import (
    ConciergeChatIn,
    ConciergeChatOut,
    ConciergeMessageOut,
    ConciergePreferencesIn,
    ConciergePreferencesOut,
    ConciergeSessionOut,
    ConciergeStatusOut,
)
from app.core.config import get_settings
from app.core.rate_limit import RateLimitExceededError, check_rate_limit

router = APIRouter(prefix="/concierge", tags=["concierge"])


@router.get("/status", response_model=ConciergeStatusOut)
async def get_concierge_status(
    db: AsyncSession = Depends(get_commerce_db),
) -> ConciergeStatusOut:
    """Return RAG index status and provider configuration (no secrets)."""
    settings = get_settings()
    doc_cnt = (
        await db.execute(
            select(func.count(RagDocument.id)).where(RagDocument.is_active.is_(True))
        )
    ).scalar_one()
    chunk_cnt = (await db.execute(select(func.count(RagChunk.id)))).scalar_one()
    return ConciergeStatusOut(
        rag_backend=settings.rag_backend,
        embedding_provider=settings.embedding_provider,
        embedding_model=settings.embedding_model,
        concierge_provider=settings.concierge_provider,
        document_count=int(doc_cnt or 0),
        chunk_count=int(chunk_cnt or 0),
    )


@router.post("/chat", response_model=ConciergeChatOut)
async def concierge_chat(
    payload: ConciergeChatIn,
    request: Request,
    response: Response,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_concierge_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> ConciergeChatOut:
    """Answer a customer shopping question grounded strictly in verified catalogue & SQL."""
    client_ip = request.client.host if request.client else "unknown"
    try:
        check_rate_limit(f"concierge_chat:{client_ip}", max_requests=30, window_seconds=60)
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
        )

    guest_token = None if customer else validate_concierge_token(raw_guest_token)
    out, issued_guest = await run_concierge_turn(
        db,
        payload,
        customer_id=customer.id if customer else None,
        guest_token=guest_token,
    )
    if issued_guest:
        response.headers["X-Concierge-Session"] = issued_guest
    return out


@router.get("/session", response_model=ConciergeSessionOut)
async def get_concierge_session(
    response: Response,
    session_id: str | None = None,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_concierge_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> ConciergeSessionOut:
    """Retrieve bounded active conversation session for customer or guest."""
    guest_token = None if customer else validate_concierge_token(raw_guest_token)
    session, issued_guest = await get_or_create_concierge_session(
        db,
        session_id=session_id,
        customer_id=customer.id if customer else None,
        guest_token=guest_token,
    )
    if issued_guest:
        response.headers["X-Concierge-Session"] = issued_guest
    msgs = [
        ConciergeMessageOut(
            id=m.id,
            role=m.role,
            content=m.content,
            referenced_slugs=json.loads(m.referenced_slugs_json or "[]"),
            created_at=m.created_at,
        )
        for m in (session.messages or [])[-MAX_HISTORY_TURNS:]
    ]
    return ConciergeSessionOut(
        session_id=session.id,
        is_authenticated=bool(customer),
        expires_at=session.expires_at,
        session_memory=_parse_memory(session.session_memory_json),
        messages=msgs,
    )


@router.post("/session/reset", response_model=ConciergeSessionOut)
async def reset_concierge_session(
    response: Response,
    session_id: str | None = None,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_concierge_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> ConciergeSessionOut:
    """Reset the active conversation session and clear temporary session memory."""
    guest_token = None if customer else validate_concierge_token(raw_guest_token)
    session, issued_guest = await get_or_create_concierge_session(
        db,
        session_id=session_id,
        customer_id=customer.id if customer else None,
        guest_token=guest_token,
        reset_session=True,
    )
    if issued_guest:
        response.headers["X-Concierge-Session"] = issued_guest
    return ConciergeSessionOut(
        session_id=session.id,
        is_authenticated=bool(customer),
        expires_at=session.expires_at,
        session_memory=_parse_memory(session.session_memory_json),
        messages=[],
    )


@router.get("/preferences", response_model=ConciergePreferencesOut)
async def read_concierge_preferences(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ConciergePreferencesOut:
    """View explicitly consented persistent style preferences."""
    return await get_customer_preferences(db, customer.id)


@router.put("/preferences", response_model=ConciergePreferencesOut)
async def update_concierge_preferences(
    payload: ConciergePreferencesIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ConciergePreferencesOut:
    """Save, update, or disable persistent style preferences (requires explicit consent)."""
    return await upsert_customer_preferences(db, customer.id, payload)


@router.delete("/preferences", status_code=status.HTTP_204_NO_CONTENT)
async def remove_concierge_preferences(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    """Delete all saved Concierge preferences for the authenticated customer."""
    await delete_customer_preferences(db, customer.id)


@router.post("/reindex")
async def trigger_rag_reindex(
    force: bool = False,
    _staff: Customer = Depends(require_roles("ADMIN", "CURATOR")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, int]:
    """Incrementally reindex verified catalogue products (ADMIN/CURATOR only)."""
    return await reindex_rag_knowledge_base(db, force=force)
