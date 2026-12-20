"""Privacy-safe conversational session memory, reference resolution, and consented preferences."""

from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    ConciergeMessage,
    ConciergePreference,
    ConciergeSession,
)
from app.commerce.schemas.concierge import (
    ConciergePreferencesIn,
    ConciergePreferencesOut,
    SessionMemory,
)

CONCIERGE_SESSION_TTL_HOURS = 24
MAX_HISTORY_TURNS = 6
_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{24,128}$")

_BUDGET_RE = re.compile(r"(?:under|below|max|budget(?:\s+of)?)\s*₹?\s*([0-9][0-9,]{2,6})", re.I)
_DEPT_KEYWORDS = {
    "clothing": re.compile(r"\b(clothing|shirts?|trousers?|denim|jacket|knitwear|coat|blouson|sweater)\b", re.I),
    "footwear": re.compile(r"\b(footwear|shoes?|loafers?|sneakers?|boots?|derby|sandals?)\b", re.I),
    "accessories": re.compile(r"\b(accessories|bags?|totes?|wallets?|belts?|sunglasses|rings?|necklaces?)\b", re.I),
    "form": re.compile(r"\b(form|underwear|boxers?|briefs?|trunks?|undershirts?)\b", re.I),
    "rituals": re.compile(r"\b(rituals|skincare|cleanser|moisturiser|serum|fragrance|pomade|trimmer)\b", re.I),
}
_OCCASIONS = ("summer", "winter", "formal", "office", "work", "travel", "evening")
_STYLES = ("minimal", "relaxed", "tailored", "oversized", "slim", "boxy")
_COLORS = ("warm white", "charcoal", "black", "stone", "oxblood", "indigo", "navy", "espresso", "olive")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def generate_concierge_token() -> str:
    return secrets.token_urlsafe(32)


def validate_concierge_token(token: str | None) -> str | None:
    if not token:
        return None
    cleaned = token.strip()
    return cleaned if _TOKEN_PATTERN.match(cleaned) else None


def _parse_memory(raw_json: str) -> SessionMemory:
    try:
        data = json.loads(raw_json or "{}")
        return SessionMemory.model_validate(data)
    except Exception:
        return SessionMemory()


async def get_customer_preferences(
    db: AsyncSession, customer_id: str
) -> ConciergePreferencesOut:
    pref = (
        await db.execute(
            select(ConciergePreference).where(
                ConciergePreference.customer_id == customer_id
            )
        )
    ).scalar_one_or_none()
    if pref is None or not pref.consent_granted:
        return ConciergePreferencesOut(consent_granted=False)
    try:
        colors = json.loads(pref.color_preferences_json or "[]")
    except ValueError:
        colors = []
    return ConciergePreferencesOut(
        consent_granted=True,
        preferred_department=pref.preferred_department,
        preferred_style=pref.preferred_style,
        preferred_occasion=pref.preferred_occasion,
        color_preferences=colors if isinstance(colors, list) else [],
        budget_max_paise=pref.budget_max_paise,
        updated_at=pref.updated_at,
    )


async def upsert_customer_preferences(
    db: AsyncSession, customer_id: str, payload: ConciergePreferencesIn
) -> ConciergePreferencesOut:
    pref = (
        await db.execute(
            select(ConciergePreference).where(
                ConciergePreference.customer_id == customer_id
            )
        )
    ).scalar_one_or_none()
    now = _utcnow()
    if pref is None:
        pref = ConciergePreference(customer_id=customer_id, updated_at=now)
        db.add(pref)

    if not payload.consent_granted:
        pref.consent_granted = False
        pref.preferred_department = None
        pref.preferred_style = None
        pref.preferred_occasion = None
        pref.color_preferences_json = "[]"
        pref.budget_max_paise = None
        pref.updated_at = now
        await db.commit()
        return ConciergePreferencesOut(consent_granted=False, updated_at=now)

    pref.consent_granted = True
    pref.preferred_department = payload.preferred_department
    pref.preferred_style = payload.preferred_style
    pref.preferred_occasion = payload.preferred_occasion
    pref.color_preferences_json = json.dumps(payload.color_preferences[:10])
    pref.budget_max_paise = payload.budget_max_paise
    pref.updated_at = now
    await db.commit()
    return await get_customer_preferences(db, customer_id)


async def delete_customer_preferences(db: AsyncSession, customer_id: str) -> None:
    pref = (
        await db.execute(
            select(ConciergePreference).where(
                ConciergePreference.customer_id == customer_id
            )
        )
    ).scalar_one_or_none()
    if pref is not None:
        await db.delete(pref)
        await db.commit()


async def get_or_create_concierge_session(
    db: AsyncSession,
    *,
    session_id: str | None,
    customer_id: str | None,
    guest_token: str | None,
    reset_session: bool = False,
    ttl_hours: int = CONCIERGE_SESSION_TTL_HOURS,
) -> tuple[ConciergeSession, str | None]:
    effective_guest = None if customer_id else (guest_token or generate_concierge_token())
    now = _utcnow()

    existing: ConciergeSession | None = None
    if session_id:
        stmt = (
            select(ConciergeSession)
            .options(selectinload(ConciergeSession.messages))
            .where(
                ConciergeSession.id == session_id,
                ConciergeSession.is_active.is_(True),
            )
        )
        if customer_id:
            stmt = stmt.where(ConciergeSession.customer_id == customer_id)
        else:
            stmt = stmt.where(ConciergeSession.guest_token == effective_guest)
        candidate = (await db.execute(stmt)).scalar_one_or_none()
        if candidate is not None:
            if reset_session or _ensure_utc(candidate.expires_at) <= now:
                candidate.is_active = False
                await db.flush()
            else:
                existing = candidate

    if existing is not None:
        return (existing, effective_guest)

    # Seed new session memory ONLY from explicitly consented authenticated preferences
    initial_memory = SessionMemory()
    if customer_id:
        prefs = await get_customer_preferences(db, customer_id)
        if prefs.consent_granted:
            initial_memory = SessionMemory(
                preferred_department=prefs.preferred_department,
                requested_occasion=prefs.preferred_occasion,
                preferred_style=prefs.preferred_style,
                color_preferences=prefs.color_preferences,
                budget_max_paise=prefs.budget_max_paise,
            )

    new_session = ConciergeSession(
        customer_id=customer_id,
        guest_token=None if customer_id else effective_guest,
        session_memory_json=initial_memory.model_dump_json(),
        is_active=True,
        expires_at=now + timedelta(hours=ttl_hours),
        created_at=now,
        updated_at=now,
    )
    db.add(new_session)
    await db.commit()
    loaded = (
        await db.execute(
            select(ConciergeSession)
            .options(selectinload(ConciergeSession.messages))
            .where(ConciergeSession.id == new_session.id)
        )
    ).scalar_one()
    return (loaded, effective_guest)


def update_session_memory_from_query(
    memory: SessionMemory, query: str
) -> SessionMemory:
    """Update structured session memory from explicit customer statements (never PII/measurements)."""
    q_lower = query.lower()
    updated = memory.model_copy(deep=True)

    for dept, pat in _DEPT_KEYWORDS.items():
        if pat.search(query):
            updated.preferred_department = dept
            break

    for occ in _OCCASIONS:
        if re.search(rf"\b{occ}\b", q_lower):
            updated.requested_occasion = occ
            break

    for st in _STYLES:
        if re.search(rf"\b{st}\b", q_lower):
            updated.preferred_style = st
            break

    for col in _COLORS:
        if col in q_lower and col not in updated.color_preferences:
            updated.color_preferences = [*updated.color_preferences, col][:10]

    b_match = _BUDGET_RE.search(query)
    if b_match:
        rupees = int(b_match.group(1).replace(",", ""))
        updated.budget_max_paise = rupees * 100

    return updated


def resolve_contextual_references(
    query: str, memory: SessionMemory
) -> tuple[list[str], str | None]:
    """Resolve ordinal/pronoun references against bounded session memory.

    Returns (resolved_slugs, action_intent).
    """
    q_lower = query.lower()
    recs = memory.recommended_slugs

    action_intent: str | None = None
    if re.search(r"\b(add|save)\b.*\b(wishlist|saved)\b", q_lower):
        action_intent = "ADD_TO_WISHLIST"

    if re.search(r"\b(compare\s+(the\s+)?first\s+two|compare\s+(them|those|both))\b", q_lower):
        return (recs[:2], action_intent)

    if re.search(r"\b(second\s+(one|option|item|product)|number\s+two|#2)\b", q_lower):
        return ([recs[1]] if len(recs) >= 2 else [], action_intent)

    if re.search(r"\b(third\s+(one|option|item|product)|number\s+three|#3)\b", q_lower):
        return ([recs[2]] if len(recs) >= 3 else [], action_intent)

    if re.search(
        r"\b(first\s+(one|option|item|product)|that\s+(one|shirt|coat|jacket|shoe|loafer|trouser|item|product)|this\s+(one|product|item)|something\s+similar|similar\s+to\s+that)\b",
        q_lower,
    ) or (action_intent == "ADD_TO_WISHLIST" and re.search(r"\b(that|it|this)\b", q_lower)):
        return ([recs[0]] if recs else [], action_intent)

    return ([], action_intent)


async def append_concierge_turn(
    db: AsyncSession,
    session: ConciergeSession,
    *,
    user_query: str,
    assistant_answer: str,
    referenced_slugs: list[str],
    tools_used: list[str],
    memory: SessionMemory,
) -> None:
    now = _utcnow()
    db.add(
        ConciergeMessage(
            session_id=session.id,
            role="user",
            content=user_query,
            referenced_slugs_json="[]",
            tools_used_json="[]",
            created_at=now,
        )
    )
    db.add(
        ConciergeMessage(
            session_id=session.id,
            role="assistant",
            content=assistant_answer,
            referenced_slugs_json=json.dumps(referenced_slugs[:10]),
            tools_used_json=json.dumps(tools_used),
            created_at=now,
        )
    )
    session.session_memory_json = memory.model_dump_json()
    session.updated_at = now
    await db.commit()
