"""Repeatable concept-image validator and DB integrator for AUREN's 39 pending SKUs.

Scans frontend/public/images/concepts/<slug>/front.jpg for each item in
image_generation_manifest_39.json (or all COMING_SOON products without images),
validates file existence and JPEG 3:4 portrait aspect ratio, and inserts
product_images rows without overwriting any existing 21 images.
"""

import json
import sqlite3
import struct
import uuid
from datetime import datetime, timezone
from pathlib import Path


def _jpeg_dimensions(path: Path) -> tuple[int, int] | None:
    """Read (width, height) from JPEG SOF marker without external dependencies."""
    data = path.read_bytes()
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    idx = 2
    while idx < len(data) - 9:
        if data[idx] != 0xFF:
            idx += 1
            continue
        marker = data[idx + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[idx + 5 : idx + 9])
            return width, height
        if marker == 0xD9 or marker == 0xDA:
            break
        seg_len = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
        idx += 2 + seg_len
    return None


def integrate_concepts(
    db_path: Path,
    public_dir: Path,
    manifest_path: Path,
) -> dict[str, int]:
    """Validate generated concept images and map them into product_images."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    now = datetime.now(timezone.utc).isoformat()

    integrated = 0
    pending = 0
    invalid = 0

    for item in manifest["items"]:
        slug = item["slug"]
        rel_path = item["target_relative_path"]
        file_path = public_dir / rel_path.lstrip("/")

        if not file_path.exists():
            pending += 1
            continue

        dims = _jpeg_dimensions(file_path)
        if dims is None:
            invalid += 1
            continue
        w, h = dims
        ratio = w / h if h else 0
        if not (0.65 <= ratio <= 0.85):  # 3:4 portrait tolerance (0.75 target)
            invalid += 1
            continue

        prod_row = conn.execute(
            "SELECT id, name FROM products WHERE slug = ?", (slug,)
        ).fetchone()
        if not prod_row:
            continue
        pid, pname = prod_row

        existing = conn.execute(
            "SELECT id FROM product_images WHERE product_id = ? AND image_path IS NOT NULL",
            (pid,),
        ).fetchone()
        if existing:
            continue

        null_primary = conn.execute(
            "SELECT id FROM product_images WHERE product_id = ? AND is_primary = 1",
            (pid,),
        ).fetchone()
        if null_primary:
            conn.execute(
                "UPDATE product_images SET image_path = ? WHERE id = ?",
                (rel_path, null_primary[0]),
            )
        else:
            conn.execute(
                "INSERT INTO product_images (id, product_id, image_path, alt_text, color_name, display_order, is_primary, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()),
                    pid,
                    rel_path,
                    f"{pname} — Proposed concept study",
                    None,
                    0,
                    1,
                    now,
                ),
            )
        integrated += 1

    conn.commit()
    conn.close()
    return {"integrated": integrated, "pending": pending, "invalid": invalid}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    manifest = Path(
        "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/image_generation_manifest_39.json"
    )
    res = integrate_concepts(
        db_path=root / "backend" / "auren_commerce.db",
        public_dir=root / "frontend" / "public",
        manifest_path=manifest,
    )
    print("Concept integration result:", res)
