"""Tests for AUREN Inventory Management Foundation (Milestone 1)."""

import asyncio
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.models import Customer, InventoryMovement, Product, ProductVariant
from app.commerce.schemas.inventory import InventoryReceiveIn
from app.commerce.services.inventory_service import receive_inventory
from app.core.security import create_access_token, hash_password


async def _create_user(session: AsyncSession, *, email: str, role: str) -> tuple[Customer, dict[str, str]]:
    user = Customer(
        id=str(uuid.uuid4()),
        email=email,
        first_name=role,
        last_name="User",
        password_hash=hash_password("StrongPass123!"),
        role=role,
        is_active=True,
    )
    session.add(user)
    await session.commit()
    token, _ = create_access_token(user.id)
    return user, {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_inventory_receive_authorization(client: AsyncClient, test_session_factory) -> None:
    async with test_session_factory() as session:
        variant = await session.scalar(select(ProductVariant).limit(1))
        assert variant is not None
        _, customer_headers = await _create_user(session, email="cust_inv@example.com", role="CUSTOMER")
        _, curator_headers = await _create_user(session, email="cur_inv@example.com", role="CURATOR")

    # Unauthenticated -> 401
    r_unauth = await client.post(
        "/api/v1/admin/inventory/receive",
        json={"variant_id": variant.id, "quantity": 5, "reason": "PO-1"},
    )
    assert r_unauth.status_code == 401

    r_list_unauth = await client.get("/api/v1/admin/inventory")
    assert r_list_unauth.status_code == 401

    # Regular CUSTOMER -> 403
    r_cust = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=customer_headers,
        json={"variant_id": variant.id, "quantity": 5, "reason": "PO-1"},
    )
    assert r_cust.status_code == 403

    # CURATOR -> 200
    r_cur = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=curator_headers,
        json={"variant_id": variant.id, "quantity": 5, "reason": "PO-1"},
    )
    assert r_cur.status_code == 200


@pytest.mark.asyncio
async def test_inventory_receive_validation_and_idempotency(
    client: AsyncClient, test_session_factory
) -> None:
    async with test_session_factory() as session:
        variant = await session.scalar(select(ProductVariant).limit(1))
        assert variant is not None
        initial_stock = variant.stock_quantity
        admin, admin_headers = await _create_user(session, email="adm_inv@example.com", role="ADMIN")

    # Invalid variant -> 404
    r_missing = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=admin_headers,
        json={"variant_id": "non-existent-id", "quantity": 5, "reason": "PO-404"},
    )
    assert r_missing.status_code == 404

    # Invalid quantity -> 422
    r_zero = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=admin_headers,
        json={"variant_id": variant.id, "quantity": 0, "reason": "PO-0"},
    )
    assert r_zero.status_code == 422

    r_neg = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=admin_headers,
        json={"variant_id": variant.id, "quantity": -3, "reason": "PO-neg"},
    )
    assert r_neg.status_code == 422

    # Valid receipt with idempotency_key
    r_ok = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=admin_headers,
        json={
            "variant_id": variant.id,
            "quantity": 7,
            "reason": "PO-2026-100",
            "idempotency_key": "idem-100",
        },
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["idempotent_replay"] is False
    assert body["previous_stock_quantity"] == initial_stock
    assert body["resulting_stock_quantity"] == initial_stock + 7
    assert body["movement"]["actor_id"] == admin.id
    assert body["movement"]["quantity_change"] == 7

    # Duplicate/idempotent replay -> 200 with idempotent_replay=True, no double stock increment
    r_dup = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=admin_headers,
        json={
            "variant_id": variant.id,
            "quantity": 7,
            "reason": "PO-2026-100",
            "idempotency_key": "idem-100",
        },
    )
    assert r_dup.status_code == 200
    assert r_dup.json()["idempotent_replay"] is True
    assert r_dup.json()["resulting_stock_quantity"] == initial_stock + 7

    # Conflicting idempotency key -> 409
    r_conflict = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=admin_headers,
        json={
            "variant_id": variant.id,
            "quantity": 99,
            "reason": "PO-2026-100",
            "idempotency_key": "idem-100",
        },
    )
    assert r_conflict.status_code == 409


@pytest.mark.asyncio
async def test_inventory_concurrent_receipts_and_atomic_rollback(
    test_session_factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with test_session_factory() as session:
        variant = await session.scalar(select(ProductVariant).limit(1))
        assert variant is not None
        vid = variant.id
        start_stock = variant.stock_quantity
        admin, _ = await _create_user(session, email="conc_inv@example.com", role="ADMIN")

    async def _run_receipt(qty: int, key: str):
        async with test_session_factory() as s:
            return await receive_inventory(
                s,
                payload=InventoryReceiveIn(
                    variant_id=vid,
                    quantity=qty,
                    reason=f"Concurrent {key}",
                    idempotency_key=key,
                ),
                actor=admin,
            )

    res1, res2 = await asyncio.gather(_run_receipt(4, "conc-1"), _run_receipt(6, "conc-2"))
    assert sorted([res1.resulting_stock_quantity, res2.resulting_stock_quantity])[1] == start_stock + 10

    async with test_session_factory() as session:
        v_after = await session.scalar(select(ProductVariant).where(ProductVariant.id == vid))
        assert v_after is not None and v_after.stock_quantity == start_stock + 10

        # Atomic rollback when ledger creation fails
        async def _boom(*_args, **_kwargs):
            raise RuntimeError("Simulated ledger write failure")

        monkeypatch.setattr(session, "flush", _boom)
        with pytest.raises(RuntimeError, match="Simulated ledger write failure"):
            await receive_inventory(
                session,
                payload=InventoryReceiveIn(
                    variant_id=vid,
                    quantity=50,
                    reason="Should rollback",
                    idempotency_key="rollback-1",
                ),
                actor=admin,
            )

    async with test_session_factory() as session:
        v_check = await session.scalar(select(ProductVariant).where(ProductVariant.id == vid))
        assert v_check is not None and v_check.stock_quantity == start_stock + 10
        rolled_back_mv = await session.scalar(
            select(InventoryMovement).where(InventoryMovement.idempotency_key == "rollback-1")
        )
        assert rolled_back_mv is None


@pytest.mark.asyncio
async def test_commercial_state_separation_and_cart_protection(
    client: AsyncClient, test_session_factory
) -> None:
    async with test_session_factory() as session:
        admin, admin_headers = await _create_user(session, email="sep_adm@example.com", role="ADMIN")
        prod = await session.scalar(select(Product).limit(1))
        assert prod is not None
        prod.approval_status = "COMING_SOON"
        variant = await session.scalar(
            select(ProductVariant).where(ProductVariant.product_id == prod.id).limit(1)
        )
        assert variant is not None
        variant.stock_quantity = 0
        await session.commit()

    # Receive stock for COMING_SOON product
    r_rec = await client.post(
        "/api/v1/admin/inventory/receive",
        headers=admin_headers,
        json={"variant_id": variant.id, "quantity": 12, "reason": "Pre-approval receipt"},
    )
    assert r_rec.status_code == 200
    data = r_rec.json()
    assert data["resulting_stock_quantity"] == 12
    assert data["approval_status"] == "COMING_SOON"
    assert data["availability_state"] == "UNAVAILABLE"
    assert data["is_purchasable"] is False

    # Cart must still reject COMING_SOON product despite positive stock
    r_cart = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant.id, "quantity": 1},
    )
    assert r_cart.status_code in (400, 404)

    # Ledger immutability check
    async with test_session_factory() as session:
        mv = await session.scalar(select(InventoryMovement).limit(1))
        assert mv is not None
        mv.reason = "Tampered"
        with pytest.raises(ValueError, match="append-only"):
            await session.flush()
        await session.rollback()
