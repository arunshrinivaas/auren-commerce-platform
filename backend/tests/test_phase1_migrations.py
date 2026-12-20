"""Phase 1 migration, integrity, XOR constraint, and ORM relationship tests."""

import shutil
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.commerce.migrations import run_commerce_migrations, verify_sqlite_integrity
from app.commerce.models import (
    Cart,
    CartItem,
    Category,
    Department,
    MembershipTier,
    Product,
    ProductConfiguration,
)

LIVE_DB_PATH = Path(__file__).resolve().parents[1] / "auren_commerce.db"


def _create_pre_phase1_db(db_path: Path) -> None:
    """Create a minimal pre-Phase-1 SQLite database matching the legacy DDL."""
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;
        CREATE TABLE categories (
            id VARCHAR(36) PRIMARY KEY,
            slug VARCHAR(80) UNIQUE NOT NULL,
            name VARCHAR(120) NOT NULL,
            description TEXT NOT NULL,
            display_order INTEGER NOT NULL,
            created_at DATETIME NOT NULL
        );
        CREATE TABLE collections (
            id VARCHAR(36) PRIMARY KEY,
            slug VARCHAR(100) UNIQUE NOT NULL,
            name VARCHAR(160) NOT NULL,
            subtitle VARCHAR(255) NOT NULL,
            editorial_copy TEXT NOT NULL,
            hero_image_path VARCHAR(500),
            is_featured BOOLEAN NOT NULL,
            display_order INTEGER NOT NULL,
            created_at DATETIME NOT NULL
        );
        CREATE TABLE customers (
            id VARCHAR(36) PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            first_name VARCHAR(100) NOT NULL,
            last_name VARCHAR(100) NOT NULL,
            phone VARCHAR(30),
            is_active BOOLEAN NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE products (
            id VARCHAR(36) PRIMARY KEY,
            slug VARCHAR(140) UNIQUE NOT NULL,
            sku_prefix VARCHAR(40) UNIQUE NOT NULL,
            name VARCHAR(200) NOT NULL,
            subtitle VARCHAR(255) NOT NULL,
            description TEXT NOT NULL,
            fabric_and_care TEXT NOT NULL,
            fit_notes TEXT NOT NULL,
            price_paise INTEGER NOT NULL,
            currency VARCHAR(3) NOT NULL,
            category_id VARCHAR(36) NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
            collection_id VARCHAR(36) REFERENCES collections(id) ON DELETE SET NULL,
            is_new_arrival BOOLEAN NOT NULL,
            is_featured BOOLEAN NOT NULL,
            is_active BOOLEAN NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE product_variants (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            sku VARCHAR(80) UNIQUE NOT NULL,
            color_name VARCHAR(60) NOT NULL,
            color_hex VARCHAR(7) NOT NULL,
            size VARCHAR(20) NOT NULL,
            stock_quantity INTEGER NOT NULL,
            price_override_paise INTEGER,
            is_active BOOLEAN NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            CONSTRAINT uq_variant_product_color_size UNIQUE (product_id, color_name, size)
        );
        CREATE TABLE carts (
            id VARCHAR(36) PRIMARY KEY,
            session_token VARCHAR(128) UNIQUE NOT NULL,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE SET NULL,
            currency VARCHAR(3) NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE cart_items (
            id VARCHAR(36) PRIMARY KEY,
            cart_id VARCHAR(36) NOT NULL REFERENCES carts(id) ON DELETE CASCADE,
            variant_id VARCHAR(36) NOT NULL REFERENCES product_variants(id) ON DELETE CASCADE,
            quantity INTEGER NOT NULL,
            unit_price_paise INTEGER NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            CONSTRAINT ck_cart_items_quantity_positive CHECK (quantity > 0),
            CONSTRAINT ck_cart_items_unit_price_non_negative CHECK (unit_price_paise >= 0),
            CONSTRAINT uq_cart_items_cart_variant UNIQUE (cart_id, variant_id)
        );
        CREATE INDEX ix_cart_items_cart_id ON cart_items (cart_id);
        CREATE INDEX ix_cart_items_variant_id ON cart_items (variant_id);
        CREATE TABLE orders (
            id VARCHAR(36) PRIMARY KEY,
            order_number VARCHAR(40) UNIQUE NOT NULL,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE SET NULL,
            email VARCHAR(255) NOT NULL,
            status VARCHAR(32) NOT NULL,
            payment_status VARCHAR(32) NOT NULL,
            currency VARCHAR(3) NOT NULL,
            subtotal_paise INTEGER NOT NULL,
            shipping_paise INTEGER NOT NULL,
            tax_paise INTEGER NOT NULL,
            total_paise INTEGER NOT NULL,
            shipping_method VARCHAR(60) NOT NULL,
            shipping_address_json TEXT NOT NULL,
            billing_address_json TEXT,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE order_items (
            id VARCHAR(36) PRIMARY KEY,
            order_id VARCHAR(36) NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            variant_id VARCHAR(36) REFERENCES product_variants(id) ON DELETE SET NULL,
            product_name VARCHAR(200) NOT NULL,
            variant_label VARCHAR(120) NOT NULL,
            sku VARCHAR(80) NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price_paise INTEGER NOT NULL,
            line_total_paise INTEGER NOT NULL,
            created_at DATETIME NOT NULL
        );

        INSERT INTO categories VALUES ('cat-1', 'shirts', 'Shirts', 'Shirts', 1, '2026-01-01T00:00:00Z');
        INSERT INTO collections VALUES ('col-1', 'architectural-essentials', 'Architectural Essentials', 'Sub', 'Copy', NULL, 1, 1, '2026-01-01T00:00:00Z');
        INSERT INTO products VALUES ('prod-1', 'boxy-poplin-overshirt', 'AUR-SH-001', 'Boxy Poplin Overshirt', 'Sub', 'Desc', 'Care', 'Fit', 899000, 'INR', 'cat-1', 'col-1', 1, 1, 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        INSERT INTO product_variants VALUES ('var-1', 'prod-1', 'AUR-SH-001-WHT-M', 'Warm White', '#F7F6F3', 'M', 12, NULL, 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        INSERT INTO carts VALUES ('cart-1', 'tok-1', NULL, 'INR', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        INSERT INTO cart_items VALUES ('ci-1', 'cart-1', 'var-1', 2, 899000, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        """
    )
    conn.commit()
    conn.close()


def test_pre_phase1_migration_is_idempotent_and_preserves_data(tmp_path: Path) -> None:
    """Run all Phase 1 migrations on a pre-Phase-1 DB copy, verify idempotency and integrity."""
    db_path = tmp_path / "legacy_commerce.db"
    _create_pre_phase1_db(db_path)

    url = f"sqlite+aiosqlite:///{db_path}"
    first_run = run_commerce_migrations(url)
    assert first_run == [
        "001_phase1_reference_and_spec_tables",
        "002_phase1_seed_departments_and_tiers",
        "003_phase1_additive_columns",
        "004_phase1_rebuild_cart_items",
        "005_phase2_privacy_consent_and_constraints",
        "006_phase3_form_domain_tables",
        "007_phase3_extend_configurations_and_profiles",
        "008_reviews_and_trust",
        "009_fit_and_size_guidance",
        "010_wishlist_and_collections",
        "011_recently_viewed_and_comparison",
        "012_rag_knowledge_base",
        "013_concierge_memory",
        "014_review_provenance_and_category_attrs",
        "015_product_enquiries",
        "016_intelligence_core",
        "017_digital_wardrobe",
        "018_personal_stylist",
        "019_outfit_visualizer",
        "020_post_purchase_care",
        "021_personalisation_engine",
        "022_autonomous_workflows",
        "023_customer_profile_intelligence",
        "024_wardrobe_order_ownership_lifecycle",
        "025_commerce_outbox_events",
        "026_internal_recovery_idempotency",
    ]

    # Idempotency check
    assert run_commerce_migrations(url) == []

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    verify_sqlite_integrity(conn)

    # Verify legacy records preserved
    assert conn.execute("SELECT id, price_paise, fulfillment_mode, approval_status FROM products").fetchall() == [
        ("prod-1", 899000, "READY_TO_WEAR", "APPROVED")
    ]
    assert conn.execute("SELECT id, cart_id, variant_id, configuration_id, quantity FROM cart_items").fetchall() == [
        ("ci-1", "cart-1", "var-1", None, 2)
    ]
    assert conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0] >= 5
    assert conn.execute("SELECT COUNT(*) FROM membership_tiers").fetchone()[0] == 3

    indexes = {row[1] for row in conn.execute("PRAGMA index_list(cart_items)").fetchall()}
    assert {"uq_cart_items_rtw", "uq_cart_items_config", "ix_cart_items_configuration_id"}.issubset(
        indexes
    )
    conn.close()


@pytest.mark.skipif(not LIVE_DB_PATH.exists(), reason="auren_commerce.db not present")
def test_live_db_copy_integrity_and_record_preservation(tmp_path: Path) -> None:
    """Copy auren_commerce.db, ensure migrations are idempotent, and verify all 10 products & 89 variants."""
    copy_db = tmp_path / "live_copy.db"
    shutil.copy2(LIVE_DB_PATH, copy_db)

    run_commerce_migrations(f"sqlite+aiosqlite:///{copy_db}")
    assert run_commerce_migrations(f"sqlite+aiosqlite:///{copy_db}") == []

    conn = sqlite3.connect(copy_db)
    conn.execute("PRAGMA foreign_keys = ON")
    verify_sqlite_integrity(conn)
    assert conn.execute("SELECT COUNT(*) FROM products WHERE approval_status='APPROVED'").fetchone()[0] == 10
    assert conn.execute("SELECT COUNT(*) FROM product_variants v JOIN products p ON v.product_id = p.id WHERE p.approval_status='APPROVED'").fetchone()[0] == 89
    assert conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0] >= 5
    assert conn.execute("SELECT COUNT(*) FROM membership_tiers").fetchone()[0] == 3
    conn.close()


@pytest.mark.asyncio
async def test_cart_item_xor_constraint_and_orm_relationships(tmp_path: Path) -> None:
    """Verify CartItem XOR constraint, partial unique indexes, and Phase 1 ORM relationships."""
    copy_db = tmp_path / "auren_orm_test.db"
    _create_pre_phase1_db(copy_db)
    run_commerce_migrations(f"sqlite+aiosqlite:///{copy_db}")

    engine = create_async_engine(f"sqlite+aiosqlite:///{copy_db}", future=True)
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        depts = (await session.scalars(select(Department).order_by(Department.display_order))).all()
        assert [d.slug for d in depts] == ["clothing", "rituals", "form", "atelier", "objects", "footwear", "accessories"]

        tiers = (await session.scalars(select(MembershipTier).order_by(MembershipTier.rank))).all()
        assert [t.code for t in tiers] == ["STANDARD", "PRIVE", "ATELIER"]

        product = await session.scalar(
            select(Product)
            .options(selectinload(Product.department), selectinload(Product.variants))
            .limit(1)
        )
        assert product is not None
        assert product.department.slug == "clothing"
        product_id = product.id
        variant_id = product.variants[0].id
        price_paise = product.price_paise

        cat = await session.scalar(
            select(Category).options(selectinload(Category.department)).limit(1)
        )
        assert cat is not None
        assert cat.department.slug == "clothing"

        cart = Cart(session_token=f"test-{uuid.uuid4()}", currency="INR")
        session.add(cart)
        await session.flush()
        cart_id = cart.id

        cfg1 = ProductConfiguration(
            product_id=product_id,
            session_token=cart.session_token,
            config_hash="hash-1",
            selected_options_json='{"fabric":"stone"}',
            pricing_version=1,
            price_breakdown_json='{"total":1000}',
            computed_unit_price_paise=price_paise,
            status="DRAFT",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        cfg2 = ProductConfiguration(
            product_id=product_id,
            session_token=cart.session_token,
            config_hash="hash-2",
            selected_options_json='{"fabric":"charcoal"}',
            pricing_version=1,
            price_breakdown_json='{"total":1000}',
            computed_unit_price_paise=price_paise,
            status="DRAFT",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        session.add_all([cfg1, cfg2])
        await session.flush()
        cfg1_id = cfg1.id
        cfg2_id = cfg2.id

        # Two distinct configurations in the same cart succeed
        session.add_all(
            [
                CartItem(
                    cart_id=cart_id,
                    configuration_id=cfg1_id,
                    quantity=1,
                    unit_price_paise=price_paise,
                ),
                CartItem(
                    cart_id=cart_id,
                    configuration_id=cfg2_id,
                    quantity=1,
                    unit_price_paise=price_paise,
                ),
            ]
        )
        await session.commit()

        # Violate XOR: both variant_id and configuration_id set
        session.add(
            CartItem(
                cart_id=cart_id,
                variant_id=variant_id,
                configuration_id=cfg1_id,
                quantity=1,
                unit_price_paise=price_paise,
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()
        await session.rollback()

        # Violate XOR: neither variant_id nor configuration_id set
        session.add(
            CartItem(
                cart_id=cart_id,
                variant_id=None,
                configuration_id=None,
                quantity=1,
                unit_price_paise=price_paise,
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()
        await session.rollback()

    await engine.dispose()
