"""Grounded product knowledge normalizer, chunker, and incremental indexer."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import Product, ProductReview, RagChunk, RagDocument
from app.commerce.rag.providers import embed_document_text
from app.commerce.services.fit_service import _infer_fit_classification


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _sha256(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _estimate_tokens(text_val: str) -> int:
    return max(1, len(text_val.split()))


def _build_product_documents(
    product: Product,
    *,
    review_count: int,
    avg_rating: float | None,
    fit_counts: dict[str, int],
) -> list[tuple[str, str, str, dict]]:
    """Build normalized, strictly verified documents for one product.

    Never includes customer PII, measurements, credentials, or unverified specs.
    """
    dept_name = product.department.name if product.department else "Clothing"
    dept_slug = product.department.slug if product.department else "clothing"
    cat_name = product.category.name if product.category else ""
    cat_slug = product.category.slug if product.category else ""
    is_coming_soon = product.approval_status == "COMING_SOON"
    provenance = (
        "Currently unavailable (purchasing disabled)"
        if is_coming_soon
        else "Available for purchase"
    )

    active_variants = [v for v in (product.variants or []) if v.is_active]
    sizes: list[str] = []
    colors: list[str] = []
    for v in active_variants:
        if v.size not in sizes:
            sizes.append(v.size)
        if v.color_name not in colors:
            colors.append(v.color_name)

    base_meta = {
        "product_id": product.id,
        "product_slug": product.slug,
        "product_name": product.name,
        "department_slug": dept_slug,
        "category_slug": cat_slug,
        "approval_status": product.approval_status,
        "is_coming_soon": is_coming_soon,
    }

    docs: list[tuple[str, str, str, dict]] = []

    # 1. Overview
    overview_text = (
        f"Product: {product.name} ({product.slug}). "
        f"Department: {dept_name}. Category: {cat_name}. "
        f"Subtitle: {product.subtitle}. "
        f"Description: {product.description} "
        f"Colours: {', '.join(colors) if colors else 'Not specified'}. "
        f"Status: {provenance}."
    )
    docs.append(
        ("product_overview", f"{product.name} — Overview", overview_text, {**base_meta, "doc_type": "product_overview"})
    )

    # 2. Material & Care
    material = (
        product.apparel_spec.fabric_composition.strip()
        if product.apparel_spec and product.apparel_spec.fabric_composition.strip()
        else (
            product.object_spec.material_origin.strip()
            if getattr(product, "object_spec", None)
            and product.object_spec.material_origin.strip()
            else product.fabric_and_care.strip()
        )
    )
    ritual_extra = ""
    if getattr(product, "ritual_spec", None) and product.ritual_spec.volume_ml:
        ritual_extra = f" Volume: {product.ritual_spec.volume_ml} ml."
    if material or ritual_extra:
        mat_text = (
            f"Product: {product.name} ({product.slug}). "
            f"Department: {dept_name}. Material and Care: {material or 'Not specified'}."
            f"{ritual_extra}"
        )
    else:
        mat_text = (
            f"Product: {product.name} ({product.slug}). "
            f"Material and Care: Not specified."
        )
    docs.append(
        ("product_material_care", f"{product.name} — Material & Care", mat_text, {**base_meta, "doc_type": "product_material_care"})
    )

    # 3. Fit & Sizing
    fit_cls = (
        _infer_fit_classification(product)
        if dept_slug in ("clothing", "form", "footwear")
        else "REGULAR"
    )
    fit_notes = product.fit_notes.strip() or "Standard AUREN proportion."
    fit_text = (
        f"Product: {product.name} ({product.slug}). "
        f"Department: {dept_name}. Fit classification: {fit_cls}. "
        f"Fit notes: {fit_notes} "
        f"Sizes / Options: {', '.join(sizes) if sizes else 'Not specified'}."
    )
    docs.append(
        ("product_fit_sizing", f"{product.name} — Fit & Sizing", fit_text, {**base_meta, "doc_type": "product_fit_sizing"})
    )

    # 4. Published Review Aggregates (non-demo only)
    if review_count > 0 and avg_rating is not None:
        rev_text = (
            f"Product: {product.name} ({product.slug}). "
            f"Published customer reviews: {review_count}, average rating {avg_rating:.1f}/5. "
            f"Fit feedback: runs small ({fit_counts.get('RUNS_SMALL', 0)}), "
            f"true to size ({fit_counts.get('TRUE_TO_SIZE', 0)}), "
            f"runs large ({fit_counts.get('RUNS_LARGE', 0)})."
        )
        docs.append(
            ("product_reviews", f"{product.name} — Customer Reviews", rev_text, {**base_meta, "doc_type": "product_reviews"})
        )

    return docs


async def reindex_rag_knowledge_base(
    db: AsyncSession, *, force: bool = False
) -> dict[str, int]:
    """Incrementally index approved & coming-soon products into RagDocument/RagChunk/FTS5."""
    products = (
        await db.execute(
            select(Product)
            .options(
                selectinload(Product.department),
                selectinload(Product.category),
                selectinload(Product.variants),
                selectinload(Product.apparel_spec),
                selectinload(Product.ritual_spec),
                selectinload(Product.object_spec),
            )
            .where(
                Product.is_active.is_(True),
                Product.approval_status.in_(("APPROVED", "COMING_SOON")),
            )
        )
    ).scalars().unique().all()

    # Load published non-demo review aggregates
    rev_agg_rows = (
        await db.execute(
            select(
                ProductReview.product_id,
                func.count(ProductReview.id),
                func.avg(ProductReview.rating),
            )
            .where(
                ProductReview.status == "PUBLISHED",
                ProductReview.review_origin == "CUSTOMER",
                ProductReview.is_demo.is_(False),
            )
            .group_by(ProductReview.product_id)
        )
    ).all()
    rev_aggs = {
        r[0]: (int(r[1]), float(r[2]) if r[2] is not None else None)
        for r in rev_agg_rows
    }

    fit_rows = (
        await db.execute(
            select(
                ProductReview.product_id,
                ProductReview.fit_feedback,
                func.count(ProductReview.id),
            )
            .where(
                ProductReview.status == "PUBLISHED",
                ProductReview.review_origin == "CUSTOMER",
                ProductReview.is_demo.is_(False),
                ProductReview.fit_feedback.is_not(None),
            )
            .group_by(ProductReview.product_id, ProductReview.fit_feedback)
        )
    ).all()
    fit_by_prod: dict[str, dict[str, int]] = {}
    for pid, fb, cnt in fit_rows:
        fit_by_prod.setdefault(pid, {})[str(fb)] = int(cnt)

    existing_docs = (
        await db.execute(
            select(RagDocument).options(selectinload(RagDocument.chunks))
        )
    ).scalars().unique().all()
    existing_by_key = {
        (d.source_table, d.source_id, d.doc_type): d for d in existing_docs
    }

    seen_keys: set[tuple[str, str, str]] = set()
    created = 0
    updated = 0
    unchanged = 0
    deleted = 0

    for prod in products:
        rcount, ravg = rev_aggs.get(prod.id, (0, None))
        doc_specs = _build_product_documents(
            prod,
            review_count=rcount,
            avg_rating=ravg,
            fit_counts=fit_by_prod.get(prod.id, {}),
        )
        dept_slug = prod.department.slug if prod.department else "clothing"
        cat_slug = prod.category.slug if prod.category else ""

        for doc_type, title, content, meta in doc_specs:
            key = ("products", prod.id, doc_type)
            seen_keys.add(key)
            content_hash = _sha256(f"{title}\n{content}\n{prod.approval_status}")

            existing = existing_by_key.get(key)
            if (
                not force
                and existing is not None
                and existing.content_sha256 == content_hash
                and existing.is_active
                and existing.chunks
            ):
                unchanged += 1
                continue

            if existing is not None:
                for old_chunk in existing.chunks:
                    await db.execute(
                        text("DELETE FROM rag_chunks_fts WHERE chunk_id = :cid"),
                        {"cid": old_chunk.id},
                    )
                    await db.delete(old_chunk)
                await db.flush()
                doc = existing
                doc.product_slug = prod.slug
                doc.department_slug = dept_slug
                doc.category_slug = cat_slug
                doc.approval_status = prod.approval_status
                doc.content_sha256 = content_hash
                doc.source_updated_at = prod.updated_at
                doc.indexed_at = _utcnow()
                doc.is_active = True
                updated += 1
            else:
                doc = RagDocument(
                    source_table="products",
                    source_id=prod.id,
                    product_slug=prod.slug,
                    doc_type=doc_type,
                    department_slug=dept_slug,
                    category_slug=cat_slug,
                    approval_status=prod.approval_status,
                    content_sha256=content_hash,
                    source_updated_at=prod.updated_at,
                    indexed_at=_utcnow(),
                    is_active=True,
                )
                db.add(doc)
                await db.flush()
                created += 1

            vec, prov, model_name = embed_document_text(f"{title}\n{content}")
            chunk = RagChunk(
                document_id=doc.id,
                chunk_index=0,
                title=title,
                content=content,
                metadata_json=json.dumps(meta),
                embedding_json=json.dumps(vec),
                embedding_provider=prov,
                embedding_model=model_name,
                embedding_dim=len(vec),
                token_estimate=_estimate_tokens(content),
            )
            db.add(chunk)
            await db.flush()
            await db.execute(
                text(
                    "INSERT INTO rag_chunks_fts (chunk_id, product_slug, title, content) "
                    "VALUES (:cid, :slug, :title, :content)"
                ),
                {
                    "cid": chunk.id,
                    "slug": prod.slug,
                    "title": title,
                    "content": content,
                },
            )

    # Remove orphaned or unpublished/DRAFT documents
    for key, doc in existing_by_key.items():
        if key not in seen_keys:
            for old_chunk in doc.chunks:
                await db.execute(
                    text("DELETE FROM rag_chunks_fts WHERE chunk_id = :cid"),
                    {"cid": old_chunk.id},
                )
            await db.delete(doc)
            deleted += 1

    await db.commit()
    return {
        "created": created,
        "updated": updated,
        "unchanged": unchanged,
        "deleted": deleted,
    }
