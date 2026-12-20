"""Tests for conversational context, expiration, reset, isolation, and consented preferences."""

from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text

from app.commerce.models import ConciergeSession
from app.commerce.rag.indexer import reindex_rag_knowledge_base
from app.commerce.seed_catalogue_60 import seed_catalogue_60


async def _register_and_login(client: AsyncClient, email: str) -> str:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "first_name": "Mem",
            "last_name": "Tester",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200, login.text
    return login.json()["token"]["access_token"]


async def _setup_rag(session) -> None:
    await session.execute(
        text(
            "CREATE VIRTUAL TABLE IF NOT EXISTS rag_chunks_fts USING fts5("
            "chunk_id UNINDEXED, product_slug, title, content, tokenize='porter unicode61')"
        )
    )
    await session.commit()
    await seed_catalogue_60(session)
    await reindex_rag_knowledge_base(session)


@pytest.mark.asyncio
async def test_multiturn_reference_reset_expiration_and_isolation(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await _setup_rag(session)

    # 1. Guest Turn 1: Search cotton shirt with budget & occasion
    t1 = await client.post(
        "/api/v1/concierge/chat",
        json={"message": "Boxy Poplin Overshirt for summer under ₹10000"},
    )
    assert t1.status_code == 200
    guest_tok = t1.headers.get("X-Concierge-Session")
    assert guest_tok and len(guest_tok) >= 24
    sid = t1.json()["session_id"]
    assert t1.json()["session_memory"]["requested_occasion"] == "summer"
    assert t1.json()["session_memory"]["budget_max_paise"] == 1000000

    # 2. Guest Turn 2: Pronoun follow-up + wishlist confirmation (does not auto-add)
    t2 = await client.post(
        "/api/v1/concierge/chat",
        json={"message": "Add that to my wishlist", "session_id": sid},
        headers={"X-Concierge-Session": guest_tok},
    )
    assert t2.status_code == 200
    assert t2.json()["pending_action"]["action_type"] == "ADD_TO_WISHLIST"
    assert t2.json()["pending_action"]["product_slug"] == "boxy-poplin-overshirt"

    # 3. Cross-session isolation: different guest token cannot access sid's memory
    t_other = await client.post(
        "/api/v1/concierge/chat",
        json={"message": "Add that to my wishlist", "session_id": sid},
        headers={"X-Concierge-Session": "other_guest_token_12345678901234"},
    )
    assert t_other.status_code == 200
    assert t_other.json()["session_id"] != sid
    assert t_other.json()["pending_action"] is None

    # 4. Reset clears session memory
    rst = await client.post(
        f"/api/v1/concierge/session/reset?session_id={sid}",
        headers={"X-Concierge-Session": guest_tok},
    )
    assert rst.status_code == 200
    assert rst.json()["session_id"] != sid
    assert rst.json()["session_memory"]["recommended_slugs"] == []

    # 5. Expired session creates a fresh session
    async with test_session_factory() as session:
        row = (
            await session.execute(
                select(ConciergeSession).where(ConciergeSession.id == rst.json()["session_id"])
            )
        ).scalar_one()
        row.expires_at = datetime.now(timezone.utc) - timedelta(hours=2)
        await session.commit()

    after_exp = await client.post(
        "/api/v1/concierge/chat",
        json={"message": "Add that to my wishlist", "session_id": rst.json()["session_id"]},
        headers={"X-Concierge-Session": guest_tok},
    )
    assert after_exp.status_code == 200
    assert after_exp.json()["session_id"] != rst.json()["session_id"]
    assert after_exp.json()["pending_action"] is None


@pytest.mark.asyncio
async def test_consented_preferences_crud_and_guest_exclusion(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await _setup_rag(session)

    # Guests cannot read/save permanent preferences
    assert (await client.get("/api/v1/concierge/preferences")).status_code == 401

    token = await _register_and_login(client, "pref_user@example.com")
    hdr = {"Authorization": f"Bearer {token}"}

    # Default: consent_granted=False
    p0 = await client.get("/api/v1/concierge/preferences", headers=hdr)
    assert p0.status_code == 200
    assert p0.json()["consent_granted"] is False

    # Save with explicit consent
    p1 = await client.put(
        "/api/v1/concierge/preferences",
        json={
            "consent_granted": True,
            "preferred_department": "clothing",
            "preferred_style": "minimal",
            "preferred_occasion": "office",
            "color_preferences": ["charcoal"],
            "budget_max_paise": 1200000,
        },
        headers=hdr,
    )
    assert p1.status_code == 200
    assert p1.json()["consent_granted"] is True
    assert p1.json()["preferred_style"] == "minimal"

    # New session inherits consented preferences
    sess = await client.get("/api/v1/concierge/session", headers=hdr)
    assert sess.status_code == 200
    assert sess.json()["session_memory"]["preferred_style"] == "minimal"

    # Delete preferences
    d = await client.delete("/api/v1/concierge/preferences", headers=hdr)
    assert d.status_code == 204
    p2 = await client.get("/api/v1/concierge/preferences", headers=hdr)
    assert p2.json()["consent_granted"] is False
