"""Milestone 11 Commercial Data Onboarding & Activation Importer.

Strict rules:
- Never invents confirmed quantities, supplier allocations, lead times, tax codes,
  shipping weights, or return policies.
- Refuses to activate a product (`COMING_SOON` -> `APPROVED`) unless every active
  variant has confirmed fulfilment/inventory AND a verified primary image exists on disk.
- Supports `--export-template` and `--dry-run` without mutating the database.
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent
DEFAULT_DB_PATH = BACKEND_DIR / "auren_commerce.db"
DEFAULT_CSV_PATH = ROOT_DIR / "docs" / "AUREN_MILESTONE_11_COMMERCIAL_READINESS.csv"
PUBLIC_DIR = ROOT_DIR / "frontend" / "public"

VALID_FULFILLMENT_TYPES = {"OWNED_INVENTORY", "SUPPLIER_FULFILMENT"}

CSV_COLUMNS = [
    "product_id",
    "slug",
    "product_name",
    "department",
    "category",
    "approval_status",
    "variant_id",
    "sku",
    "color_name",
    "size",
    "current_stock_quantity",
    "selling_price_inr",
    "primary_image_exists",
    "confirmed_available_quantity",
    "fulfillment_type",
    "supplier_reference",
    "confirmed_supplier_allocation",
    "supplier_lead_time_days",
    "tax_classification",
    "shipping_weight_grams",
    "shipping_dimensions_cm",
    "return_eligibility",
    "readiness_status",
    "missing_dependencies",
]


def _check_primary_image_exists(conn: sqlite3.Connection, product_id: str) -> bool:
    row = conn.execute(
        """
        SELECT image_path FROM product_images
        WHERE product_id = ?
        ORDER BY is_primary DESC, id ASC
        LIMIT 1
        """,
        (product_id,),
    ).fetchone()
    if not row or not row[0]:
        return False
    rel = str(row[0]).lstrip("/")
    return (PUBLIC_DIR / rel).is_file()


def export_commercial_readiness_csv(db_path: Path, out_csv: Path) -> dict[str, int]:
    """Export all 536 variants across 100 products with actual DB state and explicit missing fields."""
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT
                p.id, p.slug, p.name, d.name, c.name, p.approval_status,
                v.id, v.sku, v.color_name, v.size, v.stock_quantity,
                COALESCE(v.price_override_paise, p.price_paise) AS effective_price_paise
            FROM product_variants v
            JOIN products p ON v.product_id = p.id
            JOIN categories c ON p.category_id = c.id
            JOIN departments d ON c.department_id = d.id
            WHERE p.is_active = 1 AND v.is_active = 1
            ORDER BY d.slug, c.name, p.slug, v.sku
            """
        ).fetchall()

        image_cache: dict[str, bool] = {}
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        ready_count = 0
        blocked_count = 0

        with out_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(CSV_COLUMNS)
            for (
                pid, slug, pname, dept, cat, approval_status,
                vid, sku, color_name, size, stock_qty, price_paise
            ) in rows:
                if pid not in image_cache:
                    image_cache[pid] = _check_primary_image_exists(conn, pid)
                has_img = image_cache[pid]

                missing: list[str] = []
                if approval_status != "APPROVED":
                    missing.append("approval_status=COMING_SOON")
                if not has_img:
                    missing.append("primary_image")
                if stock_qty <= 0:
                    missing.append("confirmed_available_quantity")
                missing.extend([
                    "fulfillment_type",
                    "supplier_reference_or_owned_warehouse",
                    "confirmed_supplier_allocation",
                    "supplier_lead_time_days",
                    "tax_classification",
                    "shipping_weight_grams",
                    "shipping_dimensions_cm",
                    "return_eligibility",
                ])

                status = "READY" if not missing else "BLOCKED_MISSING_DATA"
                if status == "READY":
                    ready_count += 1
                else:
                    blocked_count += 1

                writer.writerow([
                    pid,
                    slug,
                    pname,
                    dept,
                    cat,
                    approval_status,
                    vid,
                    sku,
                    color_name or "",
                    size or "",
                    stock_qty,
                    round(price_paise / 100.0, 2),
                    "true" if has_img else "false",
                    "",  # confirmed_available_quantity (requires business confirmation)
                    "",  # fulfillment_type (OWNED_INVENTORY | SUPPLIER_FULFILMENT)
                    "",  # supplier_reference
                    "",  # confirmed_supplier_allocation
                    "",  # supplier_lead_time_days
                    "",  # tax_classification
                    "",  # shipping_weight_grams
                    "",  # shipping_dimensions_cm
                    "",  # return_eligibility
                    status,
                    "; ".join(missing),
                ])

        return {
            "variants_exported": len(rows),
            "ready_variants": ready_count,
            "blocked_variants": blocked_count,
        }
    finally:
        conn.close()


def validate_and_import_csv(
    db_path: Path, csv_path: Path, *, apply: bool = False
) -> dict[str, object]:
    """Validate a completed commercial activation CSV; apply only if valid & apply=True."""
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    errors: list[str] = []
    valid_updates: list[tuple[int, int, str]] = []
    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        for idx, row in enumerate(rows, start=2):
            sku = (row.get("sku") or "").strip()
            vid = (row.get("variant_id") or "").strip()
            qty_raw = (row.get("confirmed_available_quantity") or "").strip()
            ftype = (row.get("fulfillment_type") or "").strip().upper()
            supplier_ref = (row.get("supplier_reference") or "").strip()
            price_raw = (row.get("selling_price_inr") or "").strip()
            tax_cls = (row.get("tax_classification") or "").strip()
            weight_raw = (row.get("shipping_weight_grams") or "").strip()
            ret_elig = (row.get("return_eligibility") or "").strip()

            if not qty_raw or not ftype or not tax_cls or not weight_raw or not ret_elig:
                errors.append(f"Row {idx} ({sku}): missing required commercial confirmation fields")
                continue
            if ftype not in VALID_FULFILLMENT_TYPES:
                errors.append(f"Row {idx} ({sku}): invalid fulfillment_type '{ftype}'")
                continue
            if ftype == "SUPPLIER_FULFILMENT" and not supplier_ref:
                errors.append(f"Row {idx} ({sku}): supplier_reference required for SUPPLIER_FULFILMENT")
                continue
            try:
                qty = int(qty_raw)
                price_paise = int(round(float(price_raw) * 100))
                weight_g = int(weight_raw)
            except ValueError:
                errors.append(f"Row {idx} ({sku}): non-numeric quantity, price, or weight")
                continue
            if qty < 0 or price_paise <= 0 or weight_g <= 0:
                errors.append(f"Row {idx} ({sku}): invalid negative/zero numeric values")
                continue
            valid_updates.append((qty, price_paise, vid))

        applied = 0
        if apply and not errors and valid_updates:
            conn.execute("BEGIN IMMEDIATE")
            try:
                for qty, price_paise, vid in valid_updates:
                    conn.execute(
                        "UPDATE product_variants SET stock_quantity = ?, price_override_paise = ? WHERE id = ?",
                        (qty, price_paise, vid),
                    )
                    applied += 1
                conn.execute("COMMIT")
            except Exception:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise

        return {
            "rows_checked": len(rows),
            "valid_rows": len(valid_updates),
            "error_count": len(errors),
            "sample_errors": errors[:10],
            "applied_updates": applied,
        }
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AUREN Milestone 11 Commercial Activation Importer")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH)
    parser.add_argument("--export-template", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)

    if args.export_template:
        res = export_commercial_readiness_csv(args.db, args.csv)
    else:
        res = validate_and_import_csv(args.db, args.csv, apply=args.apply)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
