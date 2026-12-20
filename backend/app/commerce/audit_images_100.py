"""Reusable automated image audit & validation script for the 100-product AUREN catalogue.

Safe to run repeatedly (read-only on DB & filesystem; writes audit outputs to docs/).
"""

import csv
import json
import sqlite3
import struct
from collections import Counter
from pathlib import Path


def _image_info(path: Path) -> tuple[str, int, int] | None:
    """Return (format, width, height) for JPEG/PNG without external dependencies."""
    if not path.exists() or not path.is_file():
        return None
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return "PNG", w, h
    if len(data) >= 4 and data[:2] == b"\xff\xd8":
        idx = 2
        while idx < len(data) - 9:
            if data[idx] != 0xFF:
                idx += 1
                continue
            marker = data[idx + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[idx + 5 : idx + 9])
                return "JPEG", w, h
            if marker in (0xD9, 0xDA):
                break
            seg_len = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
            idx += 2 + seg_len
    return None


def run_audit(root: Path, browser_loaded_map: dict[str, bool] | None = None) -> dict:
    db_path = root / "backend" / "auren_commerce.db"
    public_dir = root / "frontend" / "public"
    docs_dir = root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    products = conn.execute(
        """
        SELECT p.id, p.sku_prefix, p.slug, p.name, d.slug, d.name,
               c.slug, c.name, p.approval_status
        FROM products p
        JOIN departments d ON p.department_id = d.id
        JOIN categories c ON p.category_id = c.id
        ORDER BY d.display_order, c.display_order, p.sku_prefix
        """
    ).fetchall()

    # Track all files on disk under products/ and concepts/
    disk_files = set()
    for sub in ("products", "concepts"):
        base = public_dir / "images" / sub
        if base.exists():
            for fp in base.rglob("*"):
                if fp.is_file() and fp.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                    disk_files.add("/" + str(fp.relative_to(public_dir)).replace("\\", "/"))

    mapped_paths_all = []
    audit_rows = []
    status_counts = Counter()
    broken_paths = []
    invalid_images = []

    for pid, sku_prefix, slug, name, d_slug, d_name, c_slug, c_name, app_status in products:
        variants = conn.execute(
            "SELECT DISTINCT color_name FROM product_variants WHERE product_id = ? AND is_active = 1",
            (pid,),
        ).fetchall()
        distinct_colors = {v[0] for v in variants if v[0]}

        imgs = conn.execute(
            "SELECT image_path, color_name, is_primary FROM product_images WHERE product_id = ? ORDER BY display_order",
            (pid,),
        ).fetchall()

        valid_imgs = [i for i in imgs if i[0]]
        primary_row = next((i for i in imgs if i[2] == 1), None)
        primary_path = primary_row[0] if primary_row and primary_row[0] else (valid_imgs[0][0] if valid_imgs else "")

        primary_exists = False
        primary_info = None
        if primary_path:
            fp = public_dir / primary_path.lstrip("/")
            primary_exists = fp.exists()
            if not primary_exists:
                broken_paths.append((slug, primary_path))
            else:
                primary_info = _image_info(fp)
                if primary_info is None:
                    invalid_images.append((slug, primary_path))

        for path, _, _ in valid_imgs:
            mapped_paths_all.append((slug, path))

        gallery_count = len(valid_imgs)
        covered_colors = {i[1] for i in valid_imgs if i[1]}
        colourway_image_count = len(covered_colors)

        # Determine image_source, image_type, image_status, required_action
        if not primary_path:
            image_source = "none"
            image_type = "concept_placeholder"
            image_status = "CONCEPT_FALLBACK"
            required_action = "Generate 3:4 concept image and map gallery"
        elif not primary_exists:
            image_source = "database"
            image_type = "broken"
            image_status = "MISSING_FILE"
            required_action = f"Restore missing file {primary_path}"
        elif primary_info is None:
            image_source = "database"
            image_type = "invalid"
            image_status = "INVALID_IMAGE"
            required_action = f"Replace unreadable image {primary_path}"
        elif app_status == "APPROVED":
            image_source = "local_products"
            image_type = "verified_production"
            if len(distinct_colors) > colourway_image_count:
                image_status = "MISSING_COLOURWAY_IMAGES"
                missing_cols = sorted(distinct_colors - covered_colors)
                required_action = f"Add genuine photos for colourways: {', '.join(missing_cols)}"
            elif gallery_count < 3:
                image_status = "MISSING_GALLERY"
                required_action = "Add alternate angle/detail/editorial views"
            else:
                image_status = "COMPLETE"
                required_action = "None"
        else:
            image_source = "generated_concept"
            image_type = "proposed_concept"
            image_status = "MISSING_GALLERY"
            required_action = "Primary concept present; add gallery/colourway views when in production"

        primary_loads = (
            browser_loaded_map.get(slug, primary_exists and primary_info is not None)
            if browser_loaded_map is not None
            else (primary_exists and primary_info is not None)
        )

        status_counts[image_status] += 1
        audit_rows.append({
            "product_id": pid,
            "sku_prefix": sku_prefix,
            "slug": slug,
            "product_name": name,
            "department": d_name,
            "category": c_name,
            "approval_status": app_status,
            "primary_image_path": primary_path or "",
            "primary_image_exists": str(primary_exists).lower(),
            "primary_image_loads": str(primary_loads).lower(),
            "gallery_count": gallery_count,
            "colourway_image_count": colourway_image_count,
            "image_source": image_source,
            "image_type": image_type,
            "image_status": image_status,
            "required_action": required_action,
        })

    # Detect duplicates across different products and unmapped files
    path_owners: dict[str, set[str]] = {}
    for slug, p in mapped_paths_all:
        path_owners.setdefault(p, set()).add(slug)
    duplicate_mappings = {p: sorted(s) for p, s in path_owners.items() if len(s) > 1}
    unmapped_files = sorted(disk_files - set(path_owners.keys()))

    csv_path = docs_dir / "auren_100_product_image_audit.csv"
    fieldnames = [
        "product_id", "sku_prefix", "slug", "product_name", "department", "category",
        "approval_status", "primary_image_path", "primary_image_exists", "primary_image_loads",
        "gallery_count", "colourway_image_count", "image_source", "image_type",
        "image_status", "required_action",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(audit_rows)

    conn.close()
    return {
        "total_products": len(audit_rows),
        "status_counts": dict(status_counts),
        "broken_paths": broken_paths,
        "invalid_images": invalid_images,
        "duplicate_mappings": duplicate_mappings,
        "unmapped_files": unmapped_files,
        "csv_path": str(csv_path),
    }


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[3]
    summary = run_audit(project_root)
    print(json.dumps(summary, indent=2))
