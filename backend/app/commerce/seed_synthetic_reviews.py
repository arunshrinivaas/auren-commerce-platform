"""Deterministic synthetic demonstration review seeder for AUREN Milestone 10.

IMPORTANT:
- Every generated review is strictly labelled `review_origin = 'SYNTHETIC_DEMO'` and `is_demo = True`.
- Never sets `verified_purchase = True` or creates `review_eligibility` records.
- Refuses to execute when `ENVIRONMENT=production`.
- Supports `--dry-run` and `--rollback` (removes ONLY synthetic demo records).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sqlite3
import sys
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = BACKEND_DIR / "auren_commerce.db"
DEMO_CUSTOMER_ID = "00000000-0000-4000-8000-00000000de30"
DEMO_CUSTOMER_EMAIL = "demo-reviewer@auren.invalid"

# Exact global distribution across 1,000 reviews (10 per product x 100 products)
TARGET_RATING_COUNTS = {5: 350, 4: 300, 3: 200, 2: 100, 1: 50}

# 4 balanced 10-rating profiles (25 products each -> 350x5, 300x4, 200x3, 100x2, 50x1)
RATING_PROFILES: tuple[list[int], ...] = (
    [5, 5, 5, 5, 4, 4, 4, 3, 3, 2],
    [5, 5, 5, 4, 4, 4, 3, 3, 2, 1],
    [5, 5, 5, 5, 4, 4, 3, 3, 2, 1],
    [5, 5, 5, 4, 4, 4, 4, 3, 3, 2],
)

DEPARTMENT_ATTRIBUTES: dict[str, tuple[str, ...]] = {
    "clothing": ("fit", "fabric_quality", "comfort", "stitching", "colour_accuracy", "value_for_money"),
    "footwear": ("size_accuracy", "comfort", "construction", "material_quality", "finish", "value_for_money"),
    "form": ("fit", "comfort", "fabric", "stitching", "breathability", "construction"),
    "rituals": ("texture", "fragrance", "application", "packaging", "ease_of_use", "value_for_money"),
    "accessories": ("material_quality", "finish", "functionality", "durability", "design", "value_for_money"),
}

FIRST_NAMES = (
    "Aarav", "Rohan", "Vikram", "Kabir", "Siddharth", "Arjun", "Dev", "Nikhil",
    "Pranav", "Karan", "Aditya", "Rahul", "Varun", "Ishaan", "Anirudh", "Sameer",
    "Tushar", "Gaurav", "Manish", "Harsh", "Rishabh", "Yash", "Kunal", "Saurabh",
    "Meera", "Ananya", "Neha", "Priya", "Kavya", "Divya",
)

LAST_NAMES = (
    "Mehta", "Nair", "Kapoor", "Sharma", "Iyer", "Desai", "Verma", "Joshi",
    "Kulkarni", "Rao", "Malhotra", "Bhat", "Sen", "Chatterjee", "Menon", "Patel",
    "Bose", "Chopra", "Banerjee", "Shetty", "Sinha", "Gupta", "Reddy", "Pillai",
)

TITLES_BY_RATING: dict[int, tuple[str, ...]] = {
    5: (
        "Clean cut and easy to wear",
        "Held up well after regular use",
        "Exactly what I expected",
        "Understated and well finished",
        "Comfortable from day one",
        "Solid everyday option",
        "Neat proportions and finish",
        "Worth keeping in rotation",
    ),
    4: (
        "Good overall, minor note on sizing",
        "Reliable piece for daily use",
        "Well put together with one small caveat",
        "Clean look, takes a little getting used to",
        "Decent value for the finish",
        "Mostly happy with this",
        "Works well for office and travel",
        "Nice balance without overdoing it",
    ),
    3: (
        "Fine for casual use, nothing extraordinary",
        "Mixed feelings on the fit",
        "Acceptable but not a standout",
        "Usable, though expected slightly more",
        "Middle of the road for the price",
        "Looks good, practical side is average",
    ),
    2: (
        "Did not quite work for me",
        "Expected better comfort at this price",
        "Proportion felt slightly off",
        "Underwhelming after a few uses",
        "Returned after trying at home",
    ),
    1: (
        "Not suitable for my needs",
        "Disappointed with the overall feel",
        "Did not match expectations",
        "Returned — not for me",
    ),
}


def _short_product_ref(name: str) -> str:
    return name.strip()


def _build_body(
    rng: random.Random,
    *,
    dept: str,
    category: str,
    name: str,
    colour: str | None,
    rating: int,
    idx: int,
) -> str:
    colour_note = f" in {colour}" if colour else ""
    cat_lower = category.lower()

    if dept == "clothing":
        if rating == 5:
            templates = [
                f"Wore the {name}{colour_note} through a full workday in humid weather and it stayed comfortable without feeling stiff. The drape sits cleanly on the shoulders.",
                f"Bought {name}{colour_note} for regular smart-casual wear. Stitching around the seams is neat and the fabric feels substantial without being heavy.",
                f"Good everyday {cat_lower} piece. The cut is balanced, colour matches the listing photos closely, and it layers easily.",
                f"Simple, no-fuss {name}. Washed once on a gentle cycle and it held its shape well.",
            ]
        elif rating == 4:
            templates = [
                f"The {name}{colour_note} looks sharp and feels comfortable indoors, though I needed a moment to adjust to the relaxed cut.",
                f"Clean finish on the {name}. Slightly warmer than I expected for peak afternoon sun, but great for evenings and AC offices.",
                f"Happy with the colour tone{colour_note} and overall stitching. Sizing is true, maybe half a step roomier through the torso.",
                f"Solid {cat_lower} staple. Nothing flashy, just clean proportions and decent weight.",
            ]
        elif rating == 3:
            templates = [
                f"The {name}{colour_note} looks decent on, though the fabric feels a bit stiffer out of the box than I hoped.",
                f"Fit around the shoulders is fine, but the length felt slightly long for my frame. Kept it for occasional wear.",
                f"Average experience overall. Looks neat enough for work, though the price feels slightly steep for a {cat_lower} basic.",
            ]
        elif rating == 2:
            templates = [
                f"Tried the {name}{colour_note} at home and found the cut awkward around the waist. Fabric looked fine, just not flattering on me.",
                f"Expected a softer hand-feel on the {name}. After one wear it creased more than I prefer for travel.",
            ]
        else:
            templates = [
                f"The {name}{colour_note} did not sit right on my shoulders and felt uncomfortable after an hour. Returned it.",
                f"Sizing felt inconsistent with my usual size in this category, so I could not keep the {name}.",
            ]
    elif dept == "footwear":
        if rating == 5:
            templates = [
                f"Wore the {name}{colour_note} for a long dinner and walking commute—comfortable footbed and clean profile right out of the box.",
                f"The {name} has a tidy silhouette that works with both trousers and denim. Break-in took barely two wears.",
                f"Good grip and neat welt finishing on the {name}{colour_note}. True to my usual UK size.",
            ]
        elif rating == 4:
            templates = [
                f"Clean lines on the {name}{colour_note}. The heel counter felt firm on day one, then softened nicely by the third wear.",
                f"Looks sharp and well balanced. Width is comfortable for standard feet, though wide feet might want to check sizing carefully.",
                f"Solid everyday pair. Finish looks clean and understated without loud branding.",
            ]
        elif rating == 3:
            templates = [
                f"The {name}{colour_note} looks smart, but the sole feels firmer than expected on hard pavement.",
                f"Sizing ran slightly snug near the toe box for me. Wearable with thin socks, just not an all-day walking pair.",
            ]
        elif rating == 2:
            templates = [
                f"Found the {name}{colour_note} too stiff around the ankle after two short outings. Ended up switching back to my older pair.",
                f"Finish looked okay, but the arch support felt flat for my foot shape.",
            ]
        else:
            templates = [
                f"The {name}{colour_note} pinched across the forefoot even after trying a thicker sock stretch. Had to return.",
                f"Not comfortable for my feet—felt heavy and rigid from the first try-on.",
            ]
    elif dept == "form":
        if rating == 5:
            templates = [
                f"The {name}{colour_note} stays in place all day without bunching or digging in at the waistband.",
                f"Light, breathable feel on the {name}. Seams are flat and unobtrusive under tailored trousers.",
                f"Bought one to test and the fit is genuinely supportive without feeling tight.",
            ]
        elif rating == 4:
            templates = [
                f"Comfortable everyday {cat_lower} option. Waistband holds well after washing, though leg opening sits slightly higher than I'm used to.",
                f"Clean construction on the {name}{colour_note}. Soft against the skin and easy for daily wear.",
            ]
        elif rating == 3:
            templates = [
                f"The {name} is decent, though it feels slightly warmer in humid weather than my usual daily pairs.",
                f"Fit is okay around the waist, a bit snugger through the thigh than expected.",
            ]
        elif rating == 2:
            templates = [
                f"The waistband on the {name} rolled slightly when sitting for long stretches at a desk.",
            ]
        else:
            templates = [
                f"Fit did not suit me at all—felt restrictive compared to the size guide.",
            ]
    elif dept == "rituals":
        if rating == 5:
            templates = [
                f"The {name} settles quickly without leaving a greasy film. Packaging feels sturdy on the bathroom shelf.",
                f"Easy to work into a morning routine—mild, clean scent and a little goes a long way.",
                f"Practical dispenser and pleasant texture on the {name}. Does not feel heavy in humid weather.",
            ]
        elif rating == 4:
            templates = [
                f"Liked the texture and understated bottle design of the {name}. Takes a few extra seconds to absorb, then feels fine.",
                f"Clean, subtle scent profile on the {name}. Good daily staple, though a travel size would be handy.",
            ]
        elif rating == 3:
            templates = [
                f"The {name} is pleasant to apply and the bottle looks neat, though the scent fades quite fast.",
                f"Works fine as an everyday {cat_lower} item, just feels fairly standard for the price.",
            ]
        elif rating == 2:
            templates = [
                f"Found the texture of the {name} slightly heavier than I like for daytime use.",
                f"The pump/closure felt a bit finicky after a week, though the product itself is okay.",
            ]
        else:
            templates = [
                f"The scent profile of the {name} was not to my taste at all, so I stopped using it.",
                f"Did not suit my daily routine—felt either too heavy or awkward to apply evenly.",
            ]
    else:  # accessories
        if rating == 5:
            templates = [
                f"The {name}{colour_note} feels well proportioned and practical for daily carry. Clean hardware without unnecessary flash.",
                f"Neat finishing on the {name}. Holds essentials securely and pairs easily with neutral outfits.",
                f"Picked up the {name}{colour_note} for work and weekend use—compact, tidy, and easy to live with.",
            ]
        elif rating == 4:
            templates = [
                f"Clean design on the {name}{colour_note}. Slightly firmer at first, then settles nicely with regular handling.",
                f"Good everyday utility. The {name} looks sharp and keeps pockets or bags organised.",
            ]
        elif rating == 3:
            templates = [
                f"The {name}{colour_note} looks minimal and clean, though storage/capacity is a little tighter than I pictured.",
                f"Decent finish for the price, nothing particularly surprising either way.",
            ]
        elif rating == 2:
            templates = [
                f"The {name}{colour_note} felt smaller in hand than expected and less practical for my daily carry.",
                f"Hardware felt slightly light compared to the rest of the piece.",
            ]
        else:
            templates = [
                f"The {name}{colour_note} did not fit my daily routine—returned after checking the size in person.",
                f"Clasp/closure felt awkward to use one-handed, so I could not keep it.",
            ]

    return templates[(idx + rng.randrange(len(templates))) % len(templates)]


def _clamp_attr(val: int) -> int:
    return max(1, min(5, val))


def _build_category_ratings(
    rng: random.Random, dept: str, rating: int
) -> tuple[dict[str, int], int, int | None, int, int]:
    keys = DEPARTMENT_ATTRIBUTES.get(dept, DEPARTMENT_ATTRIBUTES["accessories"])
    cat_ratings: dict[str, int] = {}
    for k in keys:
        delta = rng.choice((-1, 0, 0, 0, 1)) if rating in (2, 3, 4) else (rng.choice((-1, 0, 0)) if rating == 5 else rng.choice((0, 0, 1)))
        cat_ratings[k] = _clamp_attr(rating + delta)

    quality_r = cat_ratings.get("fabric_quality") or cat_ratings.get("material_quality") or cat_ratings.get("fabric") or cat_ratings.get("texture") or rating
    fit_r = cat_ratings.get("fit") or cat_ratings.get("size_accuracy")
    comfort_r = cat_ratings.get("comfort") or cat_ratings.get("ease_of_use") or cat_ratings.get("functionality") or rating
    value_r = cat_ratings.get("value_for_money") or cat_ratings.get("construction") or rating
    return cat_ratings, quality_r, fit_r, comfort_r, value_r


def _fit_feedback_for(rng: random.Random, dept: str, rating: int) -> str | None:
    if dept not in ("clothing", "footwear", "form"):
        return None
    if rating >= 4:
        return rng.choices(["TRUE_TO_SIZE", "RUNS_SMALL", "RUNS_LARGE"], weights=[72, 14, 14], k=1)[0]
    if rating == 3:
        return rng.choices(["TRUE_TO_SIZE", "RUNS_SMALL", "RUNS_LARGE"], weights=[50, 25, 25], k=1)[0]
    return rng.choices(["RUNS_SMALL", "RUNS_LARGE", "TRUE_TO_SIZE"], weights=[45, 40, 15], k=1)[0]


def generate_synthetic_reviews(conn: sqlite3.Connection) -> list[dict]:
    """Generate deterministic 1,000 synthetic demo reviews across all 100 active products."""
    products = conn.execute(
        """
        SELECT p.id, p.slug, p.name, p.description, c.name AS category_name, d.slug AS dept_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        JOIN departments d ON c.department_id = d.id
        WHERE p.is_active = 1
        ORDER BY d.slug, c.name, p.slug
        """
    ).fetchall()

    if len(products) != 100:
        raise RuntimeError(f"Expected 100 active products, found {len(products)}.")

    # Fetch available colours per product
    color_rows = conn.execute(
        "SELECT product_id, color_name FROM product_variants WHERE color_name IS NOT NULL"
    ).fetchall()
    colors_by_product: dict[str, list[str]] = {}
    for pid, cname in color_rows:
        if cname and cname not in colors_by_product.setdefault(pid, []):
            colors_by_product[pid].append(cname)

    # Real customer names to avoid colliding with real accounts
    real_names = {
        f"{r[0]} {r[1]}".strip().lower()
        for r in conn.execute("SELECT first_name, last_name FROM customers WHERE id != ?", (DEMO_CUSTOMER_ID,)).fetchall()
    }

    base_end = datetime(2026, 12, 15, 18, 0, 0, tzinfo=timezone.utc)
    records: list[dict] = []

    for p_idx, (pid, slug, pname, _desc, cat_name, dept_slug) in enumerate(products):
        rng = random.Random(f"auren-m10-{slug}")
        ratings = list(RATING_PROFILES[p_idx % len(RATING_PROFILES)])
        rng.shuffle(ratings)

        used_names: set[str] = set()
        prod_colors = colors_by_product.get(pid, [])

        for r_idx, rating in enumerate(ratings):
            # Unique synthetic display name per product, avoiding real customer names
            for attempt in range(50):
                fn = FIRST_NAMES[(p_idx * 7 + r_idx * 3 + attempt) % len(FIRST_NAMES)]
                ln = LAST_NAMES[(p_idx * 5 + r_idx * 11 + attempt) % len(LAST_NAMES)]
                candidate = f"{fn} {ln}"
                if candidate not in used_names and candidate.lower() not in real_names:
                    used_names.add(candidate)
                    display_name = candidate
                    break
            else:
                display_name = f"Demo Reviewer {p_idx + 1}-{r_idx + 1}"

            colour = prod_colors[r_idx % len(prod_colors)] if prod_colors else None
            title = TITLES_BY_RATING[rating][(p_idx + r_idx) % len(TITLES_BY_RATING[rating])]
            body = _build_body(
                rng,
                dept=dept_slug,
                category=cat_name,
                name=pname,
                colour=colour,
                rating=rating,
                idx=r_idx,
            )
            fit_fb = _fit_feedback_for(rng, dept_slug, rating)
            cat_ratings, q_r, f_r, c_r, v_r = _build_category_ratings(rng, dept_slug, rating)

            days_ago = rng.randint(2, 360)
            hours_ago = rng.randint(0, 23)
            created_at = (base_end - timedelta(days=days_ago, hours=hours_ago)).isoformat()

            rev_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"auren:synthetic-review:{slug}:{r_idx}"))
            attr_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"auren:synthetic-review-attr:{slug}:{r_idx}"))

            records.append(
                {
                    "id": rev_id,
                    "attr_id": attr_id,
                    "product_id": pid,
                    "slug": slug,
                    "product_name": pname,
                    "department": dept_slug,
                    "category": cat_name,
                    "rating": rating,
                    "title": title,
                    "body": body,
                    "fit_feedback": fit_fb,
                    "reviewer_display_name": display_name,
                    "created_at": created_at,
                    "quality_rating": q_r,
                    "fit_rating": f_r,
                    "comfort_rating": c_r,
                    "value_rating": v_r,
                    "category_ratings_json": json.dumps(cat_ratings, sort_keys=True),
                }
            )

    return records


def validate_generated_records(records: list[dict]) -> None:
    """Assert exact counts, distribution, and zero verified-purchase flags."""
    if len(records) != 1000:
        raise AssertionError(f"Expected 1000 records, got {len(records)}")
    by_prod = Counter(r["product_id"] for r in records)
    if len(by_prod) != 100 or any(v != 10 for v in by_prod.values()):
        raise AssertionError("Expected exactly 10 reviews for each of 100 products")
    by_rating = Counter(r["rating"] for r in records)
    for k, expected in TARGET_RATING_COUNTS.items():
        if by_rating[k] != expected:
            raise AssertionError(f"Rating {k} count {by_rating[k]} != {expected}")


def rollback_synthetic_reviews(conn: sqlite3.Connection) -> int:
    """Remove ONLY synthetic demo reviews; never touch genuine CUSTOMER reviews."""
    cur = conn.execute(
        "DELETE FROM product_reviews WHERE review_origin = 'SYNTHETIC_DEMO' OR is_demo = 1"
    )
    return cur.rowcount


def seed_synthetic_reviews(
    db_path: Path, *, dry_run: bool = False, rollback: bool = False
) -> dict[str, int]:
    env = os.getenv("ENVIRONMENT", "development").strip().lower()
    if env == "production":
        raise RuntimeError("Refusing to seed or modify synthetic demo reviews in production.")

    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        conn.execute("PRAGMA foreign_keys = ON")

        if rollback:
            conn.execute("BEGIN IMMEDIATE")
            deleted = rollback_synthetic_reviews(conn)
            conn.execute("COMMIT")
            return {"deleted": deleted, "inserted": 0, "skipped": 0}

        records = generate_synthetic_reviews(conn)
        validate_generated_records(records)

        if dry_run:
            existing = conn.execute(
                "SELECT COUNT(*) FROM product_reviews WHERE review_origin = 'SYNTHETIC_DEMO'"
            ).fetchone()[0]
            return {"total_generated": len(records), "existing_synthetic": existing, "inserted": 0}

        now_iso = datetime.now(timezone.utc).isoformat()
        conn.execute("BEGIN IMMEDIATE")
        try:
            # Ensure dedicated non-login demo customer row exists
            conn.execute(
                """
                INSERT OR IGNORE INTO customers (
                    id, email, first_name, last_name, password_hash, role, is_active, created_at, updated_at
                ) VALUES (?, ?, 'AUREN', 'Demo', '!disabled-demo-account', 'CUSTOMER', 0, ?, ?)
                """,
                (DEMO_CUSTOMER_ID, DEMO_CUSTOMER_EMAIL, now_iso, now_iso),
            )

            inserted = 0
            skipped = 0
            for rec in records:
                exists = conn.execute(
                    "SELECT 1 FROM product_reviews WHERE id = ?", (rec["id"],)
                ).fetchone()
                if exists:
                    skipped += 1
                    continue

                conn.execute(
                    """
                    INSERT INTO product_reviews (
                        id, product_id, customer_id, order_item_id, rating, title, body,
                        fit_feedback, verified_purchase, status, review_origin, reviewer_display_name,
                        is_demo, helpful_count, report_count, edited_at, created_at, updated_at
                    ) VALUES (?, ?, ?, NULL, ?, ?, ?, ?, 0, 'PUBLISHED', 'SYNTHETIC_DEMO', ?, 1, 0, 0, NULL, ?, ?)
                    """,
                    (
                        rec["id"],
                        rec["product_id"],
                        DEMO_CUSTOMER_ID,
                        rec["rating"],
                        rec["title"],
                        rec["body"],
                        rec["fit_feedback"],
                        rec["reviewer_display_name"],
                        rec["created_at"],
                        rec["created_at"],
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO review_attributes (
                        id, review_id, quality_rating, fit_rating, comfort_rating, value_rating,
                        category_ratings_json, positive_themes_json, complaint_themes_json, quality_flags_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, '[]', '[]', '[]')
                    """,
                    (
                        rec["attr_id"],
                        rec["id"],
                        rec["quality_rating"],
                        rec["fit_rating"],
                        rec["comfort_rating"],
                        rec["value_rating"],
                        rec["category_ratings_json"],
                    ),
                )
                inserted += 1

            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise

        fk_err = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_err:
            raise RuntimeError(f"Foreign key check failed after seeding: {fk_err}")

        return {"inserted": inserted, "skipped": skipped, "total": len(records)}
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AUREN Milestone 10 Synthetic Demo Review Seeder")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Path to SQLite commerce DB")
    parser.add_argument("--dry-run", action="store_true", help="Validate without modifying database")
    parser.add_argument("--rollback", action="store_true", help="Remove ONLY SYNTHETIC_DEMO reviews")
    args = parser.parse_args(argv)

    result = seed_synthetic_reviews(args.db, dry_run=args.dry_run, rollback=args.rollback)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
