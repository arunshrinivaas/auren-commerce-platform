"""Versioned, idempotent SQLite migration runner for AUREN commerce.

Runs through a dedicated sqlite3 connection BEFORE SQLAlchemy ORM initialization,
preserving all existing records, identifiers, and foreign-key integrity.
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from app.commerce.models.department import (
    CLOTHING_DEPARTMENT_ID,
    DEFAULT_DEPARTMENTS,
)
from app.commerce.models.membership import DEFAULT_MEMBERSHIP_TIERS


def resolve_sqlite_path(database_url: str) -> Path | None:
    """Extract filesystem path from a SQLite SQLAlchemy URL (None for :memory: or non-SQLite)."""
    for prefix in ("sqlite+aiosqlite:///", "sqlite:///"):
        if database_url.startswith(prefix):
            raw = database_url[len(prefix) :]
            if raw == ":memory:":
                return None
            return Path(raw)
    return None


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {row[1] for row in rows}


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _add_column_if_missing(
    conn: sqlite3.Connection,
    table: str,
    column: str,
    ddl_fragment: str,
) -> None:
    if _table_exists(conn, table) and column not in _column_names(conn, table):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_fragment}")


def _migration_001_phase1_tables(conn: sqlite3.Connection) -> None:
    """Create Phase 1 department, membership, spec, curation, batch, and config tables."""
    stmts = [
        """
        CREATE TABLE IF NOT EXISTS departments (
            id VARCHAR(36) PRIMARY KEY,
            slug VARCHAR(60) UNIQUE NOT NULL,
            name VARCHAR(120) NOT NULL,
            tagline VARCHAR(200) NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT '',
            display_order INTEGER NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_departments_slug ON departments (slug)",
        """
        CREATE TABLE IF NOT EXISTS membership_tiers (
            code VARCHAR(32) PRIMARY KEY,
            name VARCHAR(120) NOT NULL,
            rank INTEGER NOT NULL DEFAULT 0,
            entitlements_json TEXT NOT NULL DEFAULT '{}',
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS customer_memberships (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL,
            tier_code VARCHAR(32) NOT NULL DEFAULT 'STANDARD',
            status VARCHAR(32) NOT NULL DEFAULT 'ACTIVE',
            started_at DATETIME NOT NULL,
            expires_at DATETIME,
            granted_by_admin_id VARCHAR(36),
            reason VARCHAR(255) NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE CASCADE,
            FOREIGN KEY(tier_code) REFERENCES membership_tiers (code) ON DELETE RESTRICT
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_customer_memberships_customer_id ON customer_memberships (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_customer_memberships_status ON customer_memberships (status)",
        "CREATE INDEX IF NOT EXISTS ix_customer_memberships_customer_status ON customer_memberships (customer_id, status)",
        """
        CREATE TABLE IF NOT EXISTS membership_audit_logs (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL,
            previous_tier VARCHAR(32),
            new_tier VARCHAR(32) NOT NULL,
            action VARCHAR(40) NOT NULL,
            actor_id VARCHAR(36),
            reason VARCHAR(255) NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_membership_audit_logs_customer_id ON membership_audit_logs (customer_id)",
        """
        CREATE TABLE IF NOT EXISTS role_audit_logs (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL,
            previous_role VARCHAR(32) NOT NULL,
            new_role VARCHAR(32) NOT NULL,
            actor_id VARCHAR(36),
            reason VARCHAR(255) NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_role_audit_logs_customer_id ON role_audit_logs (customer_id)",
        """
        CREATE TABLE IF NOT EXISTS product_apparel_specs (
            product_id VARCHAR(36) PRIMARY KEY,
            silhouette VARCHAR(120) NOT NULL DEFAULT '',
            fabric_composition VARCHAR(255) NOT NULL DEFAULT '',
            gsm_weight INTEGER,
            weave_type VARCHAR(120) NOT NULL DEFAULT '',
            fit_profile VARCHAR(120) NOT NULL DEFAULT '',
            care_instructions TEXT NOT NULL DEFAULT '',
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS product_ritual_specs (
            product_id VARCHAR(36) PRIMARY KEY,
            skin_type VARCHAR(120) NOT NULL DEFAULT 'All',
            formulation_notes TEXT NOT NULL DEFAULT '',
            key_actives_json TEXT NOT NULL DEFAULT '[]',
            volume_ml INTEGER,
            scent_profile VARCHAR(160) NOT NULL DEFAULT '',
            usage_ritual TEXT NOT NULL DEFAULT '',
            shelf_life_months INTEGER,
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS product_object_specs (
            product_id VARCHAR(36) PRIMARY KEY,
            material_origin VARCHAR(200) NOT NULL DEFAULT '',
            dimensions_mm VARCHAR(120) NOT NULL DEFAULT '',
            weight_grams INTEGER,
            finish VARCHAR(120) NOT NULL DEFAULT '',
            craft_technique VARCHAR(200) NOT NULL DEFAULT '',
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS product_curation_profiles (
            product_id VARCHAR(36) PRIMARY KEY,
            design_identity_summary TEXT NOT NULL DEFAULT '',
            functional_purpose VARCHAR(200) NOT NULL DEFAULT '',
            construction_signature VARCHAR(200) NOT NULL DEFAULT '',
            silhouette_code VARCHAR(80) NOT NULL DEFAULT '',
            material_fingerprint VARCHAR(160) NOT NULL DEFAULT '',
            similarity_score_max REAL,
            flagged_similar_product_ids_json TEXT NOT NULL DEFAULT '[]',
            approval_status VARCHAR(32) NOT NULL DEFAULT 'APPROVED',
            reviewer_id VARCHAR(36),
            review_notes TEXT NOT NULL DEFAULT '',
            reviewed_at DATETIME,
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS product_batches (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL,
            variant_id VARCHAR(36),
            batch_code VARCHAR(80) UNIQUE NOT NULL,
            manufactured_at DATETIME,
            expires_at DATETIME,
            initial_units INTEGER NOT NULL DEFAULT 0,
            remaining_units INTEGER NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL,
            CONSTRAINT ck_product_batches_initial_non_negative CHECK (initial_units >= 0),
            CONSTRAINT ck_product_batches_remaining_non_negative CHECK (remaining_units >= 0),
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE,
            FOREIGN KEY(variant_id) REFERENCES product_variants (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_product_batches_product_id ON product_batches (product_id)",
        "CREATE INDEX IF NOT EXISTS ix_product_batches_variant_id ON product_batches (variant_id)",
        "CREATE INDEX IF NOT EXISTS ix_product_batches_product_expiry ON product_batches (product_id, expires_at)",
        """
        CREATE TABLE IF NOT EXISTS product_configurations (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL,
            customer_id VARCHAR(36),
            session_token VARCHAR(128),
            config_hash VARCHAR(64) NOT NULL,
            selected_options_json TEXT NOT NULL DEFAULT '{}',
            pricing_version INTEGER NOT NULL DEFAULT 1,
            price_breakdown_json TEXT NOT NULL DEFAULT '{}',
            computed_unit_price_paise INTEGER NOT NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'DRAFT',
            expires_at DATETIME,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            CONSTRAINT ck_product_configurations_price_non_negative CHECK (computed_unit_price_paise >= 0),
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE,
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE SET NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_product_configurations_product_id ON product_configurations (product_id)",
        "CREATE INDEX IF NOT EXISTS ix_product_configurations_customer_id ON product_configurations (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_product_configurations_session_token ON product_configurations (session_token)",
        "CREATE INDEX IF NOT EXISTS ix_product_configurations_config_hash ON product_configurations (config_hash)",
        "CREATE INDEX IF NOT EXISTS ix_product_configurations_status ON product_configurations (status)",
    ]
    for stmt in stmts:
        conn.execute(stmt)


def _migration_002_seed_departments_and_tiers(conn: sqlite3.Connection) -> None:
    """Idempotently seed the 5 departments and 3 membership tiers."""
    now = _utcnow_iso()
    for dept in DEFAULT_DEPARTMENTS:
        conn.execute(
            """
            INSERT INTO departments (id, slug, name, tagline, description, display_order, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(slug) DO NOTHING
            """,
            (
                dept["id"],
                dept["slug"],
                dept["name"],
                dept["tagline"],
                dept["description"],
                dept["display_order"],
                now,
            ),
        )

    for tier in DEFAULT_MEMBERSHIP_TIERS:
        conn.execute(
            """
            INSERT INTO membership_tiers (code, name, rank, entitlements_json, is_active, created_at)
            VALUES (?, ?, ?, ?, 1, ?)
            ON CONFLICT(code) DO NOTHING
            """,
            (
                tier["code"],
                tier["name"],
                tier["rank"],
                tier["entitlements_json"],
                now,
            ),
        )


def _migration_003_additive_columns(conn: sqlite3.Connection) -> None:
    """Add Phase 1 columns to existing categories, collections, products, customers, and order_items."""
    _add_column_if_missing(
        conn,
        "categories",
        "department_id",
        "VARCHAR(36) REFERENCES departments(id) ON DELETE RESTRICT",
    )
    if _table_exists(conn, "categories"):
        conn.execute("CREATE INDEX IF NOT EXISTS ix_categories_department_id ON categories (department_id)")
        conn.execute(
            "UPDATE categories SET department_id = ? WHERE department_id IS NULL",
            (CLOTHING_DEPARTMENT_ID,),
        )

    _add_column_if_missing(
        conn,
        "collections",
        "department_id",
        "VARCHAR(36) REFERENCES departments(id) ON DELETE SET NULL",
    )
    if _table_exists(conn, "collections"):
        conn.execute("CREATE INDEX IF NOT EXISTS ix_collections_department_id ON collections (department_id)")
        conn.execute(
            "UPDATE collections SET department_id = ? WHERE department_id IS NULL",
            (CLOTHING_DEPARTMENT_ID,),
        )

    _add_column_if_missing(
        conn,
        "products",
        "department_id",
        "VARCHAR(36) REFERENCES departments(id) ON DELETE RESTRICT",
    )
    _add_column_if_missing(
        conn,
        "products",
        "fulfillment_mode",
        "VARCHAR(32) NOT NULL DEFAULT 'READY_TO_WEAR'",
    )
    _add_column_if_missing(
        conn,
        "products",
        "required_membership_tier",
        "VARCHAR(32) NOT NULL DEFAULT 'STANDARD'",
    )
    _add_column_if_missing(
        conn,
        "products",
        "approval_status",
        "VARCHAR(32) NOT NULL DEFAULT 'APPROVED'",
    )
    if _table_exists(conn, "products"):
        conn.execute("CREATE INDEX IF NOT EXISTS ix_products_department_id ON products (department_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS ix_products_fulfillment_mode ON products (fulfillment_mode)")
        conn.execute("CREATE INDEX IF NOT EXISTS ix_products_approval_status ON products (approval_status)")
        conn.execute(
            "UPDATE products SET department_id = ? WHERE department_id IS NULL",
            (CLOTHING_DEPARTMENT_ID,),
        )

    _add_column_if_missing(
        conn,
        "customers",
        "role",
        "VARCHAR(32) NOT NULL DEFAULT 'CUSTOMER'",
    )

    _add_column_if_missing(
        conn,
        "order_items",
        "product_id",
        "VARCHAR(36) REFERENCES products(id) ON DELETE SET NULL",
    )
    _add_column_if_missing(
        conn,
        "order_items",
        "configuration_id",
        "VARCHAR(36) REFERENCES product_configurations(id) ON DELETE SET NULL",
    )
    _add_column_if_missing(
        conn,
        "order_items",
        "fulfillment_mode",
        "VARCHAR(32) NOT NULL DEFAULT 'READY_TO_WEAR'",
    )
    _add_column_if_missing(
        conn,
        "order_items",
        "pricing_version",
        "INTEGER",
    )
    _add_column_if_missing(
        conn,
        "order_items",
        "price_breakdown_json",
        "TEXT",
    )
    _add_column_if_missing(
        conn,
        "order_items",
        "configuration_snapshot_json",
        "TEXT",
    )
    if _table_exists(conn, "order_items"):
        conn.execute("CREATE INDEX IF NOT EXISTS ix_order_items_product_id ON order_items (product_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS ix_order_items_configuration_id ON order_items (configuration_id)")


def _migration_004_rebuild_cart_items(conn: sqlite3.Connection) -> None:
    """Rebuild cart_items to support nullable variant_id XOR configuration_id and partial unique indexes."""
    if not _table_exists(conn, "cart_items"):
        return

    cols = _column_names(conn, "cart_items")
    if "configuration_id" in cols:
        return

    conn.execute("""
        CREATE TABLE cart_items_new (
            id VARCHAR(36) NOT NULL,
            cart_id VARCHAR(36) NOT NULL,
            variant_id VARCHAR(36),
            configuration_id VARCHAR(36),
            quantity INTEGER NOT NULL,
            unit_price_paise INTEGER NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            PRIMARY KEY (id),
            CONSTRAINT ck_cart_items_quantity_positive CHECK (quantity > 0),
            CONSTRAINT ck_cart_items_unit_price_non_negative CHECK (unit_price_paise >= 0),
            CONSTRAINT ck_cart_items_variant_xor_config CHECK (
                (variant_id IS NOT NULL AND configuration_id IS NULL) OR
                (variant_id IS NULL AND configuration_id IS NOT NULL)
            ),
            FOREIGN KEY(cart_id) REFERENCES carts (id) ON DELETE CASCADE,
            FOREIGN KEY(variant_id) REFERENCES product_variants (id) ON DELETE CASCADE,
            FOREIGN KEY(configuration_id) REFERENCES product_configurations (id) ON DELETE CASCADE
        )
    """)
    conn.execute("""
        INSERT INTO cart_items_new (
            id, cart_id, variant_id, configuration_id,
            quantity, unit_price_paise, created_at, updated_at
        )
        SELECT
            id, cart_id, variant_id, NULL,
            quantity, unit_price_paise, created_at, updated_at
        FROM cart_items
    """)
    conn.execute("DROP TABLE cart_items")
    conn.execute("ALTER TABLE cart_items_new RENAME TO cart_items")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_cart_items_cart_id ON cart_items (cart_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_cart_items_variant_id ON cart_items (variant_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_cart_items_configuration_id ON cart_items (configuration_id)")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_cart_items_rtw "
        "ON cart_items (cart_id, variant_id) WHERE variant_id IS NOT NULL"
    )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_cart_items_config "
        "ON cart_items (cart_id, configuration_id) WHERE configuration_id IS NOT NULL"
    )


def _migration_005_phase2_privacy_and_constraints(conn: sqlite3.Connection) -> None:
    """Create Phase 2 privacy/consent tables and single-active-membership partial unique index."""
    stmts = [
        """
        CREATE TABLE IF NOT EXISTS customer_consents (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL,
            consent_type VARCHAR(40) NOT NULL,
            granted BOOLEAN NOT NULL DEFAULT 0,
            policy_version VARCHAR(32) NOT NULL DEFAULT '2026-01',
            granted_at DATETIME,
            revoked_at DATETIME,
            updated_at DATETIME NOT NULL,
            CONSTRAINT uq_customer_consent_type UNIQUE (customer_id, consent_type),
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_customer_consents_customer_id ON customer_consents (customer_id)",
        """
        CREATE TABLE IF NOT EXISTS consent_audit_logs (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL,
            consent_type VARCHAR(40) NOT NULL,
            action VARCHAR(40) NOT NULL,
            policy_version VARCHAR(32) NOT NULL,
            actor_id VARCHAR(36) NOT NULL,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_consent_audit_logs_customer_id ON consent_audit_logs (customer_id)",
        """
        CREATE TABLE IF NOT EXISTS customer_measurement_profiles (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL,
            profile_label VARCHAR(80) NOT NULL DEFAULT 'Primary',
            encrypted_payload BLOB,
            nonce BLOB,
            key_version INTEGER NOT NULL DEFAULT 1,
            payload_version INTEGER NOT NULL DEFAULT 1,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            last_used_at DATETIME,
            retention_expires_at DATETIME,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_measurement_profiles_customer_id ON customer_measurement_profiles (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_measurement_profiles_customer_active ON customer_measurement_profiles (customer_id, is_active)",
        """
        CREATE TABLE IF NOT EXISTS measurement_access_logs (
            id VARCHAR(36) PRIMARY KEY,
            profile_id VARCHAR(36),
            customer_id VARCHAR(36) NOT NULL,
            actor_id VARCHAR(36) NOT NULL,
            actor_role VARCHAR(32) NOT NULL,
            action VARCHAR(40) NOT NULL,
            reason VARCHAR(255) NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_measurement_access_logs_profile_id ON measurement_access_logs (profile_id)",
        "CREATE INDEX IF NOT EXISTS ix_measurement_access_logs_customer_id ON measurement_access_logs (customer_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_customer_memberships_one_active ON customer_memberships (customer_id) WHERE status = 'ACTIVE'",
    ]
    for stmt in stmts:
        conn.execute(stmt)


def _migration_006_phase3_form_domain_tables(conn: sqlite3.Connection) -> None:
    """Create Phase 3 Form, Bespoke Commission, Pattern Approval, and Manufacturing tables."""
    stmts = [
        """
        CREATE TABLE IF NOT EXISTS form_base_patterns (
            id VARCHAR(36) PRIMARY KEY,
            pattern_code VARCHAR(60) NOT NULL,
            pattern_version INTEGER NOT NULL DEFAULT 1,
            garment_type VARCHAR(60) NOT NULL,
            measurement_schema_json TEXT NOT NULL DEFAULT '{}',
            fabric_consumption_mm INTEGER NOT NULL DEFAULT 1500,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL,
            CONSTRAINT ck_pattern_consumption_positive CHECK (fabric_consumption_mm > 0),
            CONSTRAINT uq_pattern_code_version UNIQUE (pattern_code, pattern_version)
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_form_base_patterns_code ON form_base_patterns (pattern_code)",
        """
        CREATE TABLE IF NOT EXISTS product_pattern_bindings (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL,
            pattern_id VARCHAR(36) NOT NULL,
            pattern_version INTEGER NOT NULL DEFAULT 1,
            is_default BOOLEAN NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL,
            CONSTRAINT uq_product_pattern_ver UNIQUE (product_id, pattern_id, pattern_version),
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE,
            FOREIGN KEY(pattern_id) REFERENCES form_base_patterns (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_product_pattern_bindings_prod ON product_pattern_bindings (product_id)",
        """
        CREATE TABLE IF NOT EXISTS form_fabrics (
            id VARCHAR(36) PRIMARY KEY,
            material_code VARCHAR(60) NOT NULL,
            fabric_version INTEGER NOT NULL DEFAULT 1,
            name VARCHAR(160) NOT NULL,
            composition VARCHAR(255) NOT NULL DEFAULT '',
            gsm INTEGER,
            surcharge_paise INTEGER NOT NULL DEFAULT 0,
            required_membership_tier VARCHAR(32) NOT NULL DEFAULT 'STANDARD',
            available_meters_mm INTEGER NOT NULL DEFAULT 0,
            reserved_meters_mm INTEGER NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL,
            CONSTRAINT ck_form_fabrics_surcharge_non_negative CHECK (surcharge_paise >= 0),
            CONSTRAINT ck_form_fabrics_avail_non_negative CHECK (available_meters_mm >= 0),
            CONSTRAINT ck_form_fabrics_res_non_negative CHECK (reserved_meters_mm >= 0),
            CONSTRAINT uq_fabric_code_version UNIQUE (material_code, fabric_version)
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_form_fabrics_code ON form_fabrics (material_code)",
        """
        CREATE TABLE IF NOT EXISTS bespoke_option_groups (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL,
            group_code VARCHAR(60) NOT NULL,
            name VARCHAR(120) NOT NULL,
            is_required BOOLEAN NOT NULL DEFAULT 0,
            display_order INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_bespoke_option_groups_prod ON bespoke_option_groups (product_id)",
        """
        CREATE TABLE IF NOT EXISTS bespoke_options (
            id VARCHAR(36) PRIMARY KEY,
            group_id VARCHAR(36) NOT NULL,
            option_code VARCHAR(60) NOT NULL,
            option_version INTEGER NOT NULL DEFAULT 1,
            label VARCHAR(160) NOT NULL,
            charge_category VARCHAR(40) NOT NULL DEFAULT 'CONSTRUCTION',
            surcharge_paise INTEGER NOT NULL DEFAULT 0,
            required_membership_tier VARCHAR(32) NOT NULL DEFAULT 'STANDARD',
            compatible_pattern_codes_json TEXT NOT NULL DEFAULT '[]',
            incompatible_option_codes_json TEXT NOT NULL DEFAULT '[]',
            is_active BOOLEAN NOT NULL DEFAULT 1,
            CONSTRAINT ck_bespoke_options_surcharge_non_negative CHECK (surcharge_paise >= 0),
            CONSTRAINT uq_option_code_ver UNIQUE (group_id, option_code, option_version),
            FOREIGN KEY(group_id) REFERENCES bespoke_option_groups (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_bespoke_options_group ON bespoke_options (group_id)",
        """
        CREATE TABLE IF NOT EXISTS bespoke_commissions (
            id VARCHAR(36) PRIMARY KEY,
            commission_number VARCHAR(40) UNIQUE NOT NULL,
            customer_id VARCHAR(36) NOT NULL,
            product_id VARCHAR(36) NOT NULL,
            assigned_atelier_id VARCHAR(36),
            status VARCHAR(40) NOT NULL DEFAULT 'REQUESTED',
            consultation_scheduled_at DATETIME,
            consultation_notes TEXT NOT NULL DEFAULT '',
            bespoke_fee_paise INTEGER NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE CASCADE,
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE RESTRICT,
            FOREIGN KEY(assigned_atelier_id) REFERENCES customers (id) ON DELETE SET NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_bespoke_commissions_cust ON bespoke_commissions (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_bespoke_commissions_status ON bespoke_commissions (status)",
        """
        CREATE TABLE IF NOT EXISTS pattern_revisions (
            id VARCHAR(36) PRIMARY KEY,
            commission_id VARCHAR(36) NOT NULL,
            revision_number INTEGER NOT NULL DEFAULT 1,
            pattern_notes TEXT NOT NULL DEFAULT '',
            measurement_adjustments_ref VARCHAR(120) NOT NULL DEFAULT '',
            status VARCHAR(40) NOT NULL DEFAULT 'AWAITING_CLIENT_APPROVAL',
            created_by_staff_id VARCHAR(36) NOT NULL,
            created_at DATETIME NOT NULL,
            CONSTRAINT uq_commission_revision_num UNIQUE (commission_id, revision_number),
            FOREIGN KEY(commission_id) REFERENCES bespoke_commissions (id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS customer_approvals (
            id VARCHAR(36) PRIMARY KEY,
            commission_id VARCHAR(36) NOT NULL,
            pattern_revision_id VARCHAR(36) UNIQUE NOT NULL,
            customer_id VARCHAR(36) NOT NULL,
            approval_hash VARCHAR(64) NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            approved_at DATETIME NOT NULL,
            FOREIGN KEY(commission_id) REFERENCES bespoke_commissions (id) ON DELETE CASCADE,
            FOREIGN KEY(pattern_revision_id) REFERENCES pattern_revisions (id) ON DELETE CASCADE,
            FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS manufacturing_orders (
            id VARCHAR(36) PRIMARY KEY,
            production_code VARCHAR(40) UNIQUE NOT NULL,
            order_item_id VARCHAR(36) UNIQUE NOT NULL,
            commission_id VARCHAR(36),
            fabric_id VARCHAR(36),
            fabric_reserved_mm INTEGER NOT NULL DEFAULT 0,
            fabric_consumed BOOLEAN NOT NULL DEFAULT 0,
            fulfillment_mode VARCHAR(32) NOT NULL,
            status VARCHAR(40) NOT NULL DEFAULT 'ORDER_ACCEPTED',
            previous_status VARCHAR(40),
            assigned_atelier_id VARCHAR(36),
            spec_snapshot_json TEXT NOT NULL DEFAULT '{}',
            instructions_text TEXT NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            FOREIGN KEY(order_item_id) REFERENCES order_items (id) ON DELETE RESTRICT,
            FOREIGN KEY(commission_id) REFERENCES bespoke_commissions (id) ON DELETE SET NULL,
            FOREIGN KEY(fabric_id) REFERENCES form_fabrics (id) ON DELETE SET NULL,
            FOREIGN KEY(assigned_atelier_id) REFERENCES customers (id) ON DELETE SET NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_manufacturing_orders_status ON manufacturing_orders (status)",
        "CREATE INDEX IF NOT EXISTS ix_manufacturing_orders_staff ON manufacturing_orders (assigned_atelier_id)",
        """
        CREATE TABLE IF NOT EXISTS manufacturing_stage_logs (
            id VARCHAR(36) PRIMARY KEY,
            manufacturing_order_id VARCHAR(36) NOT NULL,
            from_status VARCHAR(40),
            to_status VARCHAR(40) NOT NULL,
            actor_id VARCHAR(36) NOT NULL,
            actor_role VARCHAR(32) NOT NULL,
            reason VARCHAR(255) NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL,
            FOREIGN KEY(manufacturing_order_id) REFERENCES manufacturing_orders (id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS order_measurement_snapshots (
            id VARCHAR(36) PRIMARY KEY,
            order_item_id VARCHAR(36) UNIQUE NOT NULL,
            production_code VARCHAR(40) NOT NULL,
            encrypted_payload BLOB NOT NULL,
            nonce BLOB NOT NULL,
            key_version INTEGER NOT NULL DEFAULT 1,
            payload_version INTEGER NOT NULL DEFAULT 1,
            retention_expires_at DATETIME,
            created_at DATETIME NOT NULL,
            FOREIGN KEY(order_item_id) REFERENCES order_items (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_order_meas_snap_prod ON order_measurement_snapshots (production_code)",
        """
        CREATE TABLE IF NOT EXISTS staff_measurement_grants (
            id VARCHAR(36) PRIMARY KEY,
            manufacturing_order_id VARCHAR(36) NOT NULL,
            staff_id VARCHAR(36) NOT NULL,
            granted_by_admin_id VARCHAR(36) NOT NULL,
            expires_at DATETIME NOT NULL,
            is_revoked BOOLEAN NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL,
            FOREIGN KEY(manufacturing_order_id) REFERENCES manufacturing_orders (id) ON DELETE CASCADE,
            FOREIGN KEY(staff_id) REFERENCES customers (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_staff_grants_staff_mfg ON staff_measurement_grants (staff_id, manufacturing_order_id)",
        """
        CREATE TABLE IF NOT EXISTS assignment_audit_logs (
            id VARCHAR(36) PRIMARY KEY,
            target_type VARCHAR(40) NOT NULL,
            target_id VARCHAR(36) NOT NULL,
            previous_staff_id VARCHAR(36),
            new_staff_id VARCHAR(36) NOT NULL,
            admin_id VARCHAR(36) NOT NULL,
            reason VARCHAR(255) NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_assignment_audit_target ON assignment_audit_logs (target_id)",
    ]
    for stmt in stmts:
        conn.execute(stmt)


def _migration_007_phase3_extend_configurations_and_profiles(conn: sqlite3.Connection) -> None:
    """Add versioning columns to customer_measurement_profiles and product_configurations."""
    _add_column_if_missing(
        conn,
        "customer_measurement_profiles",
        "measurement_version",
        "INTEGER NOT NULL DEFAULT 1",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "base_pattern_id",
        "VARCHAR(36) REFERENCES form_base_patterns(id) ON DELETE SET NULL",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "pattern_version",
        "INTEGER",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "fabric_id",
        "VARCHAR(36) REFERENCES form_fabrics(id) ON DELETE SET NULL",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "fabric_version",
        "INTEGER",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "measurement_profile_id",
        "VARCHAR(36) REFERENCES customer_measurement_profiles(id) ON DELETE SET NULL",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "measurement_version",
        "INTEGER",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "commission_id",
        "VARCHAR(36) REFERENCES bespoke_commissions(id) ON DELETE SET NULL",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "approval_id",
        "VARCHAR(36) REFERENCES customer_approvals(id) ON DELETE SET NULL",
    )
    _add_column_if_missing(
        conn,
        "product_configurations",
        "option_catalog_version",
        "INTEGER NOT NULL DEFAULT 1",
    )


def _migration_008_reviews_and_trust(conn: sqlite3.Connection) -> None:
    """Create customer ratings, reviews, media, votes, reports, responses, eligibility, and audit tables."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS product_reviews (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            order_item_id VARCHAR(36) NULL REFERENCES order_items(id) ON DELETE SET NULL,
            rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
            title VARCHAR(160) NOT NULL,
            body TEXT NOT NULL,
            fit_feedback VARCHAR(24) NULL,
            verified_purchase BOOLEAN NOT NULL DEFAULT 0,
            status VARCHAR(32) NOT NULL DEFAULT 'PUBLISHED',
            is_demo BOOLEAN NOT NULL DEFAULT 0,
            helpful_count INTEGER NOT NULL DEFAULT 0,
            report_count INTEGER NOT NULL DEFAULT 0,
            edited_at DATETIME NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            CONSTRAINT uq_review_customer_product_order_item UNIQUE (customer_id, product_id, order_item_id)
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_product_reviews_product_status ON product_reviews(product_id, status)",
        "CREATE INDEX IF NOT EXISTS ix_product_reviews_customer ON product_reviews(customer_id)",
        """
        CREATE TABLE IF NOT EXISTS review_attributes (
            id VARCHAR(36) PRIMARY KEY,
            review_id VARCHAR(36) NOT NULL UNIQUE REFERENCES product_reviews(id) ON DELETE CASCADE,
            quality_rating INTEGER NULL CHECK (quality_rating IS NULL OR (quality_rating >= 1 AND quality_rating <= 5)),
            fit_rating INTEGER NULL CHECK (fit_rating IS NULL OR (fit_rating >= 1 AND fit_rating <= 5)),
            comfort_rating INTEGER NULL CHECK (comfort_rating IS NULL OR (comfort_rating >= 1 AND comfort_rating <= 5)),
            value_rating INTEGER NULL CHECK (value_rating IS NULL OR (value_rating >= 1 AND value_rating <= 5)),
            positive_themes_json TEXT NOT NULL DEFAULT '[]',
            complaint_themes_json TEXT NOT NULL DEFAULT '[]',
            quality_flags_json TEXT NOT NULL DEFAULT '[]'
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS review_media (
            id VARCHAR(36) PRIMARY KEY,
            review_id VARCHAR(36) NOT NULL REFERENCES product_reviews(id) ON DELETE CASCADE,
            storage_path VARCHAR(500) NOT NULL,
            mime_type VARCHAR(64) NOT NULL,
            file_size_bytes INTEGER NOT NULL,
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            sha256_hex VARCHAR(64) NOT NULL,
            moderation_status VARCHAR(32) NOT NULL DEFAULT 'PENDING_REVIEW',
            exif_stripped BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_review_media_review_status ON review_media(review_id, moderation_status)",
        """
        CREATE TABLE IF NOT EXISTS review_votes (
            id VARCHAR(36) PRIMARY KEY,
            review_id VARCHAR(36) NOT NULL REFERENCES product_reviews(id) ON DELETE CASCADE,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            vote_type VARCHAR(16) NOT NULL DEFAULT 'HELPFUL',
            created_at DATETIME NOT NULL,
            CONSTRAINT uq_review_vote_review_customer UNIQUE (review_id, customer_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS review_reports (
            id VARCHAR(36) PRIMARY KEY,
            review_id VARCHAR(36) NOT NULL REFERENCES product_reviews(id) ON DELETE CASCADE,
            reporter_customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            reason VARCHAR(40) NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            status VARCHAR(24) NOT NULL DEFAULT 'OPEN',
            created_at DATETIME NOT NULL,
            CONSTRAINT uq_review_report_unique UNIQUE (review_id, reporter_customer_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS review_responses (
            id VARCHAR(36) PRIMARY KEY,
            review_id VARCHAR(36) NOT NULL UNIQUE REFERENCES product_reviews(id) ON DELETE CASCADE,
            responder_customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
            body TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS review_eligibility (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            order_id VARCHAR(36) NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            order_item_id VARCHAR(36) NOT NULL UNIQUE REFERENCES order_items(id) ON DELETE CASCADE,
            is_eligible BOOLEAN NOT NULL DEFAULT 1,
            has_reviewed BOOLEAN NOT NULL DEFAULT 0,
            eligible_at DATETIME NOT NULL,
            reviewed_at DATETIME NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_review_eligibility_cust_prod ON review_eligibility(customer_id, product_id)",
        """
        CREATE TABLE IF NOT EXISTS review_audit_logs (
            id VARCHAR(36) PRIMARY KEY,
            review_id VARCHAR(36) NOT NULL REFERENCES product_reviews(id) ON DELETE CASCADE,
            actor_id VARCHAR(36) NOT NULL,
            actor_role VARCHAR(32) NOT NULL,
            action VARCHAR(64) NOT NULL,
            previous_status VARCHAR(32) NULL,
            new_status VARCHAR(32) NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_review_audit_logs_review ON review_audit_logs(review_id)",
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_009_fit_and_size_guidance(conn: sqlite3.Connection) -> None:
    """Create product_fit_guides table for deterministic category/product sizing rules."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS product_fit_guides (
            product_id VARCHAR(36) PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
            fit_classification VARCHAR(24) NOT NULL DEFAULT 'REGULAR',
            sizing_system VARCHAR(32) NOT NULL DEFAULT 'ALPHA',
            body_chart_json TEXT NOT NULL DEFAULT '[]',
            garment_chart_json TEXT NOT NULL DEFAULT '[]',
            measurement_instructions_json TEXT NOT NULL DEFAULT '[]',
            cut_and_fit_notes TEXT NOT NULL DEFAULT '',
            has_verified_garment_chart BOOLEAN NOT NULL DEFAULT 0,
            updated_at DATETIME NOT NULL
        )
        """,
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_010_wishlist_and_collections(conn: sqlite3.Connection) -> None:
    """Create saved_collections and saved_collection_items tables for Wishlist & Saved Collections."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS saved_collections (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE CASCADE,
            guest_token VARCHAR(128),
            name VARCHAR(120) NOT NULL,
            is_default BOOLEAN NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            CONSTRAINT ck_saved_collections_owner_xor CHECK (
                (customer_id IS NOT NULL AND guest_token IS NULL) OR
                (customer_id IS NULL AND guest_token IS NOT NULL)
            )
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_saved_collections_customer_id ON saved_collections (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_saved_collections_guest_token ON saved_collections (guest_token)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_saved_collections_customer_default ON saved_collections (customer_id) WHERE customer_id IS NOT NULL AND is_default = 1",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_saved_collections_guest_default ON saved_collections (guest_token) WHERE guest_token IS NOT NULL AND is_default = 1",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_saved_collections_customer_name ON saved_collections (customer_id, lower(name)) WHERE customer_id IS NOT NULL",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_saved_collections_guest_name ON saved_collections (guest_token, lower(name)) WHERE guest_token IS NOT NULL",
        """
        CREATE TABLE IF NOT EXISTS saved_collection_items (
            id VARCHAR(36) PRIMARY KEY,
            collection_id VARCHAR(36) NOT NULL REFERENCES saved_collections(id) ON DELETE CASCADE,
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            created_at DATETIME NOT NULL,
            CONSTRAINT uq_saved_collection_items_prod UNIQUE (collection_id, product_id)
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_saved_collection_items_collection_id ON saved_collection_items (collection_id)",
        "CREATE INDEX IF NOT EXISTS ix_saved_collection_items_product_id ON saved_collection_items (product_id)",
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_011_recently_viewed_and_comparison(conn: sqlite3.Connection) -> None:
    """Create recently_viewed_items and comparison_items tables."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS recently_viewed_items (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE CASCADE,
            guest_token VARCHAR(128),
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            viewed_at DATETIME NOT NULL,
            CONSTRAINT ck_recently_viewed_owner_xor CHECK (
                (customer_id IS NOT NULL AND guest_token IS NULL) OR
                (customer_id IS NULL AND guest_token IS NOT NULL)
            )
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_recently_viewed_customer_id ON recently_viewed_items (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_recently_viewed_guest_token ON recently_viewed_items (guest_token)",
        "CREATE INDEX IF NOT EXISTS ix_recently_viewed_viewed_at ON recently_viewed_items (viewed_at)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_recently_viewed_customer_prod ON recently_viewed_items (customer_id, product_id) WHERE customer_id IS NOT NULL",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_recently_viewed_guest_prod ON recently_viewed_items (guest_token, product_id) WHERE guest_token IS NOT NULL",
        """
        CREATE TABLE IF NOT EXISTS comparison_items (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE CASCADE,
            guest_token VARCHAR(128),
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            position INTEGER NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL,
            CONSTRAINT ck_comparison_owner_xor CHECK (
                (customer_id IS NOT NULL AND guest_token IS NULL) OR
                (customer_id IS NULL AND guest_token IS NOT NULL)
            )
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_comparison_customer_id ON comparison_items (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_comparison_guest_token ON comparison_items (guest_token)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_comparison_customer_prod ON comparison_items (customer_id, product_id) WHERE customer_id IS NOT NULL",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_comparison_guest_prod ON comparison_items (guest_token, product_id) WHERE guest_token IS NOT NULL",
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_012_rag_knowledge_base(conn: sqlite3.Connection) -> None:
    """Create grounded RAG document, chunk, and FTS5 index tables."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS rag_documents (
            id VARCHAR(36) PRIMARY KEY,
            source_table VARCHAR(64) NOT NULL,
            source_id VARCHAR(64) NOT NULL,
            product_slug VARCHAR(140) NOT NULL,
            doc_type VARCHAR(48) NOT NULL,
            department_slug VARCHAR(64) NOT NULL DEFAULT '',
            category_slug VARCHAR(64) NOT NULL DEFAULT '',
            approval_status VARCHAR(32) NOT NULL DEFAULT 'APPROVED',
            content_sha256 VARCHAR(64) NOT NULL,
            source_updated_at DATETIME,
            indexed_at DATETIME NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            CONSTRAINT uq_rag_doc_source UNIQUE (source_table, source_id, doc_type)
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_rag_documents_slug ON rag_documents (product_slug)",
        "CREATE INDEX IF NOT EXISTS ix_rag_documents_dept ON rag_documents (department_slug, approval_status, is_active)",
        """
        CREATE TABLE IF NOT EXISTS rag_chunks (
            id VARCHAR(36) PRIMARY KEY,
            document_id VARCHAR(36) NOT NULL REFERENCES rag_documents(id) ON DELETE CASCADE,
            chunk_index INTEGER NOT NULL DEFAULT 0,
            title VARCHAR(200) NOT NULL DEFAULT '',
            content TEXT NOT NULL,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            embedding_json TEXT NOT NULL DEFAULT '[]',
            embedding_provider VARCHAR(48) NOT NULL DEFAULT 'local_hash',
            embedding_model VARCHAR(80) NOT NULL DEFAULT 'auren-local-v1',
            embedding_dim INTEGER NOT NULL DEFAULT 256,
            token_estimate INTEGER NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_rag_chunks_doc_id ON rag_chunks (document_id)",
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS rag_chunks_fts USING fts5(
            chunk_id UNINDEXED,
            product_slug,
            title,
            content,
            tokenize='porter unicode61'
        )
        """,
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_013_concierge_memory(conn: sqlite3.Connection) -> None:
    """Create concierge_sessions, concierge_messages, and concierge_preferences tables."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS concierge_sessions (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE CASCADE,
            guest_token VARCHAR(128),
            session_memory_json TEXT NOT NULL DEFAULT '{}',
            is_active BOOLEAN NOT NULL DEFAULT 1,
            expires_at DATETIME NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            CONSTRAINT ck_concierge_sessions_owner_xor CHECK (
                (customer_id IS NOT NULL AND guest_token IS NULL) OR
                (customer_id IS NULL AND guest_token IS NOT NULL)
            )
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_concierge_sessions_customer_id ON concierge_sessions (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_concierge_sessions_guest_token ON concierge_sessions (guest_token)",
        """
        CREATE TABLE IF NOT EXISTS concierge_messages (
            id VARCHAR(36) PRIMARY KEY,
            session_id VARCHAR(36) NOT NULL REFERENCES concierge_sessions(id) ON DELETE CASCADE,
            role VARCHAR(16) NOT NULL,
            content TEXT NOT NULL,
            referenced_slugs_json TEXT NOT NULL DEFAULT '[]',
            tools_used_json TEXT NOT NULL DEFAULT '[]',
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_concierge_messages_session_id ON concierge_messages (session_id, created_at)",
        """
        CREATE TABLE IF NOT EXISTS concierge_preferences (
            customer_id VARCHAR(36) PRIMARY KEY REFERENCES customers(id) ON DELETE CASCADE,
            consent_granted BOOLEAN NOT NULL DEFAULT 0,
            preferred_department VARCHAR(64),
            preferred_style VARCHAR(80),
            preferred_occasion VARCHAR(80),
            color_preferences_json TEXT NOT NULL DEFAULT '[]',
            budget_max_paise INTEGER,
            updated_at DATETIME NOT NULL
        )
        """,
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_014_review_provenance_and_category_attrs(conn: sqlite3.Connection) -> None:
    """Add explicit review_origin provenance, reviewer_display_name, and category_ratings_json."""
    rev_cols = {row[1] for row in conn.execute("PRAGMA table_info(product_reviews)").fetchall()}
    if "review_origin" not in rev_cols:
        conn.execute(
            "ALTER TABLE product_reviews ADD COLUMN review_origin VARCHAR(24) NOT NULL DEFAULT 'CUSTOMER'"
        )
    if "reviewer_display_name" not in rev_cols:
        conn.execute(
            "ALTER TABLE product_reviews ADD COLUMN reviewer_display_name VARCHAR(80)"
        )
    conn.execute(
        "UPDATE product_reviews SET review_origin = CASE WHEN is_demo = 1 THEN 'SYNTHETIC_DEMO' ELSE 'CUSTOMER' END"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_product_reviews_origin ON product_reviews (review_origin)"
    )

    attr_cols = {row[1] for row in conn.execute("PRAGMA table_info(review_attributes)").fetchall()}
    if "category_ratings_json" not in attr_cols:
        conn.execute(
            "ALTER TABLE review_attributes ADD COLUMN category_ratings_json TEXT NOT NULL DEFAULT '{}'"
        )


def _migration_015_product_enquiries(conn: sqlite3.Connection) -> None:
    """Create product_enquiries table for unfulfilled / by-enquiry catalogue pieces."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS product_enquiries (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            variant_id VARCHAR(36) REFERENCES product_variants(id) ON DELETE SET NULL,
            customer_name VARCHAR(160) NOT NULL,
            customer_email VARCHAR(255) NOT NULL,
            message TEXT NOT NULL DEFAULT '',
            consent_granted BOOLEAN NOT NULL DEFAULT 1,
            status VARCHAR(32) NOT NULL DEFAULT 'NEW',
            created_at DATETIME NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS ix_product_enquiries_product_id ON product_enquiries (product_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_product_enquiries_status ON product_enquiries (status)")


def _migration_016_intelligence_core(conn: sqlite3.Connection) -> None:
    """Create AUREN Intelligence core execution traces, proposals, approvals, and audit logs."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS agent_execution_traces (
            id VARCHAR(36) PRIMARY KEY,
            task_id VARCHAR(36) NOT NULL,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE SET NULL,
            session_id VARCHAR(64),
            agent_name VARCHAR(80) NOT NULL,
            intent VARCHAR(80) NOT NULL,
            autonomy_level INTEGER NOT NULL,
            status VARCHAR(32) NOT NULL,
            latency_ms INTEGER NOT NULL DEFAULT 0,
            prompt_tokens INTEGER NOT NULL DEFAULT 0,
            completion_tokens INTEGER NOT NULL DEFAULT 0,
            tool_calls_json TEXT NOT NULL DEFAULT '[]',
            error_message TEXT,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_agent_traces_customer_id ON agent_execution_traces (customer_id)",
        "CREATE INDEX IF NOT EXISTS ix_agent_traces_task_id ON agent_execution_traces (task_id)",
        """
        CREATE TABLE IF NOT EXISTS agent_action_proposals (
            id VARCHAR(36) PRIMARY KEY,
            trace_id VARCHAR(36) NOT NULL REFERENCES agent_execution_traces(id) ON DELETE CASCADE,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            action_type VARCHAR(64) NOT NULL,
            autonomy_level INTEGER NOT NULL,
            payload_json TEXT NOT NULL,
            payload_hash VARCHAR(64) NOT NULL,
            idempotency_key VARCHAR(128) NOT NULL UNIQUE,
            status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
            expires_at DATETIME NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_agent_proposals_customer_status ON agent_action_proposals (customer_id, status)",
        """
        CREATE TABLE IF NOT EXISTS agent_approvals (
            id VARCHAR(36) PRIMARY KEY,
            proposal_id VARCHAR(36) NOT NULL REFERENCES agent_action_proposals(id) ON DELETE CASCADE,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            decision VARCHAR(24) NOT NULL,
            bound_payload_hash VARCHAR(64) NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_agent_approvals_proposal_id ON agent_approvals (proposal_id)",
        """
        CREATE TABLE IF NOT EXISTS agent_action_audit_logs (
            id VARCHAR(36) PRIMARY KEY,
            proposal_id VARCHAR(36) REFERENCES agent_action_proposals(id) ON DELETE SET NULL,
            customer_id VARCHAR(36) REFERENCES customers(id) ON DELETE SET NULL,
            actor_id VARCHAR(36) NOT NULL,
            action VARCHAR(64) NOT NULL,
            previous_status VARCHAR(32),
            new_status VARCHAR(32),
            details_json TEXT NOT NULL DEFAULT '{}',
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_agent_audit_proposal_id ON agent_action_audit_logs (proposal_id)",
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_017_digital_wardrobe(conn: sqlite3.Connection) -> None:
    """Create Digital Wardrobe tables: items, private images, attributes, outfits, and outfit items."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS wardrobe_items (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            source_type VARCHAR(24) NOT NULL DEFAULT 'CUSTOMER_OWNED',
            product_id VARCHAR(36) REFERENCES products(id) ON DELETE SET NULL,
            order_item_id VARCHAR(36) REFERENCES order_items(id) ON DELETE SET NULL,
            category VARCHAR(64) NOT NULL,
            garment_type VARCHAR(80) NOT NULL,
            name VARCHAR(160) NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            is_favourite BOOLEAN NOT NULL DEFAULT 0,
            processing_status VARCHAR(32) NOT NULL DEFAULT 'MANUAL',
            is_deleted BOOLEAN NOT NULL DEFAULT 0,
            deleted_at DATETIME,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_wardrobe_items_customer_active ON wardrobe_items (customer_id, is_deleted)",
        """
        CREATE TABLE IF NOT EXISTS wardrobe_item_images (
            id VARCHAR(36) PRIMARY KEY,
            wardrobe_item_id VARCHAR(36) NOT NULL REFERENCES wardrobe_items(id) ON DELETE CASCADE,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            storage_path VARCHAR(500) NOT NULL,
            mime_type VARCHAR(64) NOT NULL,
            file_size_bytes INTEGER NOT NULL,
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            sha256_hex VARCHAR(64) NOT NULL,
            exif_stripped BOOLEAN NOT NULL DEFAULT 1,
            is_deleted BOOLEAN NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_wardrobe_images_item_id ON wardrobe_item_images (wardrobe_item_id)",
        "CREATE INDEX IF NOT EXISTS ix_wardrobe_images_customer_sha ON wardrobe_item_images (customer_id, sha256_hex)",
        """
        CREATE TABLE IF NOT EXISTS wardrobe_item_attributes (
            id VARCHAR(36) PRIMARY KEY,
            wardrobe_item_id VARCHAR(36) NOT NULL UNIQUE REFERENCES wardrobe_items(id) ON DELETE CASCADE,
            dominant_colors_json TEXT NOT NULL DEFAULT '[]',
            pattern VARCHAR(64) NOT NULL DEFAULT 'Solid',
            silhouette VARCHAR(64) NOT NULL DEFAULT 'Regular',
            style VARCHAR(64) NOT NULL DEFAULT 'Minimal',
            visible_features_json TEXT NOT NULL DEFAULT '[]',
            material VARCHAR(120),
            material_confirmed BOOLEAN NOT NULL DEFAULT 0,
            ai_proposed_json TEXT,
            ai_confidence FLOAT,
            customer_confirmed BOOLEAN NOT NULL DEFAULT 0,
            updated_at DATETIME NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS wardrobe_outfits (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            name VARCHAR(160) NOT NULL,
            occasion VARCHAR(80) NOT NULL DEFAULT 'Everyday',
            notes TEXT NOT NULL DEFAULT '',
            cover_image_id VARCHAR(36) REFERENCES wardrobe_item_images(id) ON DELETE SET NULL,
            is_deleted BOOLEAN NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_wardrobe_outfits_customer ON wardrobe_outfits (customer_id, is_deleted)",
        """
        CREATE TABLE IF NOT EXISTS wardrobe_outfit_items (
            id VARCHAR(36) PRIMARY KEY,
            outfit_id VARCHAR(36) NOT NULL REFERENCES wardrobe_outfits(id) ON DELETE CASCADE,
            wardrobe_item_id VARCHAR(36) NOT NULL REFERENCES wardrobe_items(id) ON DELETE CASCADE,
            slot VARCHAR(48) NOT NULL DEFAULT 'main',
            sort_order INTEGER NOT NULL DEFAULT 0,
            UNIQUE(outfit_id, wardrobe_item_id)
        )
        """,
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_018_personal_stylist(conn: sqlite3.Connection) -> None:
    """Create Personal Stylist recommendation history and outfit proposal tables."""
    statements = (
        """
        CREATE TABLE IF NOT EXISTS stylist_outfit_recommendations (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            trace_id VARCHAR(36) REFERENCES agent_execution_traces(id) ON DELETE SET NULL,
            prompt TEXT NOT NULL,
            occasion VARCHAR(80) NOT NULL,
            formality VARCHAR(64) NOT NULL,
            budget_max_paise INTEGER,
            clarification_note TEXT,
            outfits_json TEXT NOT NULL,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_stylist_recs_customer_id ON stylist_outfit_recommendations (customer_id, created_at)",
        """
        CREATE TABLE IF NOT EXISTS stylist_outfit_records (
            id VARCHAR(36) PRIMARY KEY,
            recommendation_id VARCHAR(36) NOT NULL REFERENCES stylist_outfit_recommendations(id) ON DELETE CASCADE,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            name VARCHAR(160) NOT NULL,
            occasion VARCHAR(80) NOT NULL,
            outfit_json TEXT NOT NULL,
            saved_wardrobe_outfit_id VARCHAR(36) REFERENCES wardrobe_outfits(id) ON DELETE SET NULL,
            created_at DATETIME NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_stylist_outfits_customer_id ON stylist_outfit_records (customer_id)",
    )
    for stmt in statements:
        conn.execute(stmt)


def _migration_019_outfit_visualizer(conn: sqlite3.Connection) -> None:
    """Create outfit_visualizations table for Milestone 13.3 AI Outfit Visualizer."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS outfit_visualizations (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            trace_id VARCHAR(36) REFERENCES agent_execution_traces(id) ON DELETE SET NULL,
            stylist_outfit_id VARCHAR(36) REFERENCES stylist_outfit_records(id) ON DELETE SET NULL,
            title VARCHAR(160) NOT NULL,
            scene VARCHAR(80) NOT NULL DEFAULT 'Warm Stone Studio',
            visual_style VARCHAR(80) NOT NULL DEFAULT 'Editorial Minimal',
            product_ids_json TEXT NOT NULL DEFAULT '[]',
            wardrobe_item_ids_json TEXT NOT NULL DEFAULT '[]',
            resolved_items_json TEXT NOT NULL DEFAULT '[]',
            prompt_text TEXT NOT NULL DEFAULT '',
            provider_name VARCHAR(64) NOT NULL,
            model_name VARCHAR(80) NOT NULL DEFAULT '',
            generation_status VARCHAR(32) NOT NULL,
            is_ai_generated BOOLEAN NOT NULL DEFAULT 0,
            storage_path VARCHAR(500),
            mime_type VARCHAR(64),
            idempotency_key VARCHAR(128) NOT NULL UNIQUE,
            is_saved BOOLEAN NOT NULL DEFAULT 0,
            is_deleted BOOLEAN NOT NULL DEFAULT 0,
            error_message TEXT,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_outfit_viz_customer ON outfit_visualizations (customer_id, is_deleted, created_at)"
    )


def _migration_020_post_purchase_care(conn: sqlite3.Connection) -> None:
    """Create care_history and care_reminders tables for Milestone 13.5 Post-Purchase Care."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS care_history (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            order_id VARCHAR(36) REFERENCES orders(id) ON DELETE SET NULL,
            order_item_id VARCHAR(36) REFERENCES order_items(id) ON DELETE SET NULL,
            product_id VARCHAR(36) REFERENCES products(id) ON DELETE SET NULL,
            product_slug VARCHAR(140) NOT NULL,
            product_name VARCHAR(200) NOT NULL,
            interaction_type VARCHAR(40) NOT NULL,
            question TEXT,
            answer_summary TEXT,
            verification_status VARCHAR(40) NOT NULL,
            source_reference VARCHAR(200) NOT NULL,
            trace_id VARCHAR(36),
            created_at DATETIME NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_care_history_customer_created ON care_history (customer_id, created_at)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS care_reminders (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            order_id VARCHAR(36) REFERENCES orders(id) ON DELETE SET NULL,
            order_item_id VARCHAR(36) REFERENCES order_items(id) ON DELETE SET NULL,
            product_id VARCHAR(36) REFERENCES products(id) ON DELETE SET NULL,
            product_slug VARCHAR(140) NOT NULL,
            product_name VARCHAR(200) NOT NULL,
            title VARCHAR(200) NOT NULL,
            note TEXT,
            scheduled_at_utc DATETIME NOT NULL,
            timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
            is_enabled BOOLEAN NOT NULL DEFAULT 1,
            delivery_status VARCHAR(32) NOT NULL DEFAULT 'SCHEDULED',
            delivery_error VARCHAR(255),
            idempotency_key VARCHAR(120),
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            UNIQUE(customer_id, idempotency_key)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_care_reminders_customer_sched ON care_reminders (customer_id, scheduled_at_utc)"
    )


def _migration_021_personalisation_engine(conn: sqlite3.Connection) -> None:
    """Create customer_personalisation_profiles and behavioural_events for Milestone 14.3."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS customer_personalisation_profiles (
            customer_id VARCHAR(36) PRIMARY KEY REFERENCES customers(id) ON DELETE CASCADE,
            personalisation_consent BOOLEAN NOT NULL DEFAULT 0,
            behavioural_consent BOOLEAN NOT NULL DEFAULT 0,
            preferred_categories_json TEXT NOT NULL DEFAULT '[]',
            preferred_colors_json TEXT NOT NULL DEFAULT '[]',
            preferred_styles_json TEXT NOT NULL DEFAULT '[]',
            preferred_fits_json TEXT NOT NULL DEFAULT '[]',
            preferred_occasions_json TEXT NOT NULL DEFAULT '[]',
            excluded_categories_json TEXT NOT NULL DEFAULT '[]',
            excluded_product_ids_json TEXT NOT NULL DEFAULT '[]',
            budget_min_paise INTEGER,
            budget_max_paise INTEGER,
            fit_profile_id VARCHAR(36),
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS behavioural_events (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            event_type VARCHAR(40) NOT NULL,
            product_id VARCHAR(36),
            category_slug VARCHAR(80),
            search_query VARCHAR(200),
            metadata_json TEXT NOT NULL DEFAULT '{}',
            dedup_key VARCHAR(120),
            expires_at DATETIME NOT NULL,
            created_at DATETIME NOT NULL,
            UNIQUE(customer_id, dedup_key)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_behavioural_events_customer_created ON behavioural_events (customer_id, created_at)"
    )


def _migration_022_autonomous_workflows(conn: sqlite3.Connection) -> None:
    """Create commerce_workflows and commerce_workflow_steps tables for Milestone 14.5."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS commerce_workflows (
            id VARCHAR(36) PRIMARY KEY,
            customer_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            workflow_type VARCHAR(64) NOT NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'REQUESTED',
            goal_prompt TEXT NOT NULL,
            plan_summary TEXT NOT NULL DEFAULT '',
            plan_payload_json TEXT NOT NULL DEFAULT '{}',
            payload_hash VARCHAR(64) NOT NULL,
            proposal_id VARCHAR(36) REFERENCES agent_action_proposals(id) ON DELETE SET NULL,
            idempotency_key VARCHAR(128),
            expires_at DATETIME NOT NULL,
            deadline_seconds INTEGER NOT NULL DEFAULT 30,
            max_retries INTEGER NOT NULL DEFAULT 2,
            error_message TEXT,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            UNIQUE(customer_id, idempotency_key)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_commerce_workflows_customer_created ON commerce_workflows (customer_id, created_at)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS commerce_workflow_steps (
            id VARCHAR(36) PRIMARY KEY,
            workflow_id VARCHAR(36) NOT NULL REFERENCES commerce_workflows(id) ON DELETE CASCADE,
            step_index INTEGER NOT NULL,
            step_key VARCHAR(80) NOT NULL,
            title VARCHAR(200) NOT NULL,
            requires_approval BOOLEAN NOT NULL DEFAULT 0,
            status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
            attempts INTEGER NOT NULL DEFAULT 0,
            result_json TEXT,
            error_message TEXT,
            updated_at DATETIME NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_workflow_steps_wf_idx ON commerce_workflow_steps (workflow_id, step_index)"
    )


def _migration_023_customer_profile_intelligence(conn: sqlite3.Connection) -> None:
    """Extend customer_personalisation_profiles with unified 6-category profile columns."""
    _add_column_if_missing(
        conn, "customer_personalisation_profiles", "excluded_colors_json", "TEXT NOT NULL DEFAULT '[]'"
    )
    _add_column_if_missing(
        conn, "customer_personalisation_profiles", "preferred_materials_json", "TEXT NOT NULL DEFAULT '[]'"
    )
    _add_column_if_missing(
        conn, "customer_personalisation_profiles", "appearance_preferences_json", "TEXT NOT NULL DEFAULT '{}'"
    )
    _add_column_if_missing(
        conn, "customer_personalisation_profiles", "preferred_units", "VARCHAR(8) NOT NULL DEFAULT 'cm'"
    )
    _add_column_if_missing(
        conn, "customer_personalisation_profiles", "preferred_sizes_json", "TEXT NOT NULL DEFAULT '{}'"
    )
    _add_column_if_missing(
        conn, "customer_personalisation_profiles", "attribute_provenance_json", "TEXT NOT NULL DEFAULT '{}'"
    )
    _add_column_if_missing(
        conn, "customer_measurement_profiles", "source", "VARCHAR(32) NOT NULL DEFAULT 'CUSTOMER_CONFIRMED'"
    )
    _add_column_if_missing(
        conn, "customer_measurement_profiles", "is_validated", "BOOLEAN NOT NULL DEFAULT 1"
    )
    _add_column_if_missing(
        conn, "customer_measurement_profiles", "confidence", "FLOAT NOT NULL DEFAULT 1.0"
    )
    _add_column_if_missing(
        conn, "customer_measurement_profiles", "units", "VARCHAR(8) NOT NULL DEFAULT 'cm'"
    )
    _add_column_if_missing(
        conn, "customer_measurement_profiles", "validated_at", "DATETIME"
    )


def _migration_024_wardrobe_order_ownership_lifecycle(conn: sqlite3.Connection) -> None:
    """Add order-item fulfilment lifecycle and wardrobe ownership provenance columns."""
    _add_column_if_missing(
        conn, "order_items", "fulfilment_status", "VARCHAR(32) NOT NULL DEFAULT 'PROCESSING'"
    )
    _add_column_if_missing(
        conn, "order_items", "delivered_at", "DATETIME"
    )
    _add_column_if_missing(
        conn, "wardrobe_items", "ownership_status", "VARCHAR(32) NOT NULL DEFAULT 'CONFIRMED'"
    )
    _add_column_if_missing(
        conn, "wardrobe_items", "ownership_history_json", "TEXT NOT NULL DEFAULT '[]'"
    )


def _migration_025_commerce_outbox_events(conn: sqlite3.Connection) -> None:
    """Create commerce_outbox_events table for reliable AUREN -> RECON event publishing."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS commerce_outbox_events (
            event_id VARCHAR(36) PRIMARY KEY,
            event_type VARCHAR(64) NOT NULL,
            event_version VARCHAR(16) NOT NULL DEFAULT '1.0',
            aggregate_type VARCHAR(64) NOT NULL,
            aggregate_id VARCHAR(64) NOT NULL,
            merchant_reference VARCHAR(64) NOT NULL,
            correlation_id VARCHAR(128) NOT NULL,
            payload TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            published_at DATETIME,
            claimed_at DATETIME,
            claimed_by VARCHAR(64),
            retry_count INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            status VARCHAR(32) NOT NULL DEFAULT 'PENDING'
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_commerce_outbox_status_created ON commerce_outbox_events (status, created_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_commerce_outbox_merchant_ref ON commerce_outbox_events (merchant_reference)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_commerce_outbox_corr ON commerce_outbox_events (correlation_id)"
    )


def _migration_026_internal_recovery_idempotency(conn: sqlite3.Connection) -> None:
    """Create internal_recovery_records table for RECON service-to-service recovery idempotency."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS internal_recovery_records (
            id VARCHAR(36) PRIMARY KEY,
            idempotency_key VARCHAR(128) UNIQUE NOT NULL,
            operation_type VARCHAR(64) NOT NULL,
            merchant_reference VARCHAR(64) NOT NULL,
            external_request_id VARCHAR(128) NOT NULL,
            requested_by_service VARCHAR(32) NOT NULL DEFAULT 'RECON',
            status VARCHAR(32) NOT NULL DEFAULT 'COMPLETED',
            response_json TEXT NOT NULL,
            created_at DATETIME NOT NULL
        )
    """)
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_internal_recovery_idem ON internal_recovery_records (idempotency_key)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_internal_recovery_mref ON internal_recovery_records (merchant_reference)"
    )


def _migration_027_inventory_ledger(conn: sqlite3.Connection) -> None:
    """Create append-only inventory_movements ledger table with idempotency index."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS inventory_movements (
            id VARCHAR(36) PRIMARY KEY,
            product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            variant_id VARCHAR(36) NOT NULL REFERENCES product_variants(id) ON DELETE CASCADE,
            sku VARCHAR(64) NOT NULL,
            movement_type VARCHAR(32) NOT NULL DEFAULT 'RECEIPT',
            quantity_change INTEGER NOT NULL,
            previous_stock_quantity INTEGER NOT NULL,
            resulting_stock_quantity INTEGER NOT NULL,
            reason VARCHAR(500) NOT NULL,
            actor_id VARCHAR(36) NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
            idempotency_key VARCHAR(128),
            created_at DATETIME NOT NULL
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_inventory_movements_variant_created ON inventory_movements (variant_id, created_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_inventory_movements_product_created ON inventory_movements (product_id, created_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_inventory_movements_sku ON inventory_movements (sku)"
    )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_inventory_movements_idem ON inventory_movements (idempotency_key) WHERE idempotency_key IS NOT NULL"
    )
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_inventory_movements_no_update
        BEFORE UPDATE ON inventory_movements
        BEGIN
            SELECT RAISE(ABORT, 'inventory_movements ledger is append-only');
        END;
    """)
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_inventory_movements_no_delete
        BEFORE DELETE ON inventory_movements
        BEGIN
            SELECT RAISE(ABORT, 'inventory_movements ledger is append-only');
        END;
    """)


MIGRATIONS: tuple[tuple[str, str, Callable[[sqlite3.Connection], None]], ...] = (
    ("001_phase1_reference_and_spec_tables", "Create department, membership, spec, curation, batch, and config tables", _migration_001_phase1_tables),
    ("002_phase1_seed_departments_and_tiers", "Seed 5 departments and 3 membership tiers", _migration_002_seed_departments_and_tiers),
    ("003_phase1_additive_columns", "Add Phase 1 columns to categories, collections, products, customers, order_items", _migration_003_additive_columns),
    ("004_phase1_rebuild_cart_items", "Rebuild cart_items with variant XOR configuration constraint", _migration_004_rebuild_cart_items),
    ("005_phase2_privacy_consent_and_constraints", "Create privacy/consent tables and single-active-membership index", _migration_005_phase2_privacy_and_constraints),
    ("006_phase3_form_domain_tables", "Create Form, Bespoke, Pattern, Fabric, and Manufacturing tables", _migration_006_phase3_form_domain_tables),
    ("007_phase3_extend_configurations_and_profiles", "Extend product_configurations and measurement profiles with versioning", _migration_007_phase3_extend_configurations_and_profiles),
    ("008_reviews_and_trust", "Create customer ratings, reviews, media, votes, reports, responses, eligibility, and audit tables", _migration_008_reviews_and_trust),
    ("009_fit_and_size_guidance", "Create product_fit_guides table for deterministic fit and size guidance", _migration_009_fit_and_size_guidance),
    ("010_wishlist_and_collections", "Create saved_collections and saved_collection_items tables", _migration_010_wishlist_and_collections),
    ("011_recently_viewed_and_comparison", "Create recently_viewed_items and comparison_items tables", _migration_011_recently_viewed_and_comparison),
    ("012_rag_knowledge_base", "Create grounded RAG document, chunk, and FTS5 index tables", _migration_012_rag_knowledge_base),
    ("013_concierge_memory", "Create concierge_sessions, concierge_messages, and concierge_preferences tables", _migration_013_concierge_memory),
    ("014_review_provenance_and_category_attrs", "Add review_origin provenance, reviewer_display_name, and category_ratings_json", _migration_014_review_provenance_and_category_attrs),
    ("015_product_enquiries", "Create product_enquiries table for by-enquiry catalogue pieces", _migration_015_product_enquiries),
    ("016_intelligence_core", "Create AUREN Intelligence execution traces, proposals, approvals, and audit logs", _migration_016_intelligence_core),
    ("017_digital_wardrobe", "Create Digital Wardrobe items, private images, attributes, and outfit collections", _migration_017_digital_wardrobe),
    ("018_personal_stylist", "Create Personal Stylist recommendation history and outfit proposal tables", _migration_018_personal_stylist),
    ("019_outfit_visualizer", "Create outfit_visualizations table for AI Outfit Visualizer", _migration_019_outfit_visualizer),
    ("020_post_purchase_care", "Create care_history and care_reminders tables for Post-Purchase Care Agent", _migration_020_post_purchase_care),
    ("021_personalisation_engine", "Create customer_personalisation_profiles and behavioural_events tables", _migration_021_personalisation_engine),
    ("022_autonomous_workflows", "Create commerce_workflows and commerce_workflow_steps tables", _migration_022_autonomous_workflows),
    ("023_customer_profile_intelligence", "Extend customer_personalisation_profiles with unified profile fields", _migration_023_customer_profile_intelligence),
    ("024_wardrobe_order_ownership_lifecycle", "Add order-item fulfilment lifecycle and wardrobe ownership provenance columns", _migration_024_wardrobe_order_ownership_lifecycle),
    ("025_commerce_outbox_events", "Create commerce_outbox_events table for AUREN -> RECON event publishing", _migration_025_commerce_outbox_events),
    ("026_internal_recovery_idempotency", "Create internal_recovery_records table for RECON recovery idempotency", _migration_026_internal_recovery_idempotency),
    ("027_inventory_ledger", "Create append-only inventory_movements ledger table", _migration_027_inventory_ledger),
)


def verify_sqlite_integrity(conn: sqlite3.Connection) -> None:
    """Assert PRAGMA foreign_key_check and PRAGMA integrity_check pass cleanly."""
    fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk_errors:
        raise RuntimeError(f"SQLite foreign_key_check failed: {fk_errors}")
    integrity = conn.execute("PRAGMA integrity_check").fetchone()
    if not integrity or integrity[0] != "ok":
        raise RuntimeError(f"SQLite integrity_check failed: {integrity}")


def run_commerce_migrations(database_url: str) -> list[str]:
    """Execute pending versioned migrations using a dedicated sqlite3 connection.

    Returns the list of newly applied migration version IDs.
    """
    db_path = resolve_sqlite_path(database_url)
    if db_path is None:
        return []

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, isolation_level=None)
    applied_now: list[str] = []
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version VARCHAR(80) PRIMARY KEY,
                description VARCHAR(255) NOT NULL,
                checksum VARCHAR(64) NOT NULL,
                applied_at TEXT NOT NULL
            )
        """)
        existing = {
            row[0]
            for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
        }

        for version, description, fn in MIGRATIONS:
            if version in existing:
                continue

            checksum = hashlib.sha256(f"{version}:{description}".encode()).hexdigest()
            is_table_rebuild = version == "004_phase1_rebuild_cart_items"

            if is_table_rebuild:
                conn.execute("PRAGMA foreign_keys = OFF")
            try:
                conn.execute("BEGIN IMMEDIATE")
                fn(conn)
                conn.execute(
                    """
                    INSERT INTO schema_migrations (version, description, checksum, applied_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (version, description, checksum, _utcnow_iso()),
                )
                conn.execute("COMMIT")
            except Exception:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
            finally:
                conn.execute("PRAGMA foreign_keys = ON")

            verify_sqlite_integrity(conn)
            applied_now.append(version)

        return applied_now
    finally:
        try:
            conn.execute("PRAGMA foreign_keys = ON")
        finally:
            conn.close()
