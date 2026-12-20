"""Hybrid BM25 (SQLite FTS5) + Semantic Cosine RRF Retriever with Intent Classification & Reranking."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import Product, RagChunk, RagDocument
from app.commerce.rag.providers import cosine_similarity, embed_query_text

_FTS_TERM_RE = re.compile(r"[A-Za-z0-9]{2,}")
_FIT_INTENT_RE = re.compile(r"\b(fit|size|sizing|chest|waist|shoulder|foot|uk\s+\d|cut)\b", re.I)
_MATERIAL_INTENT_RE = re.compile(r"\b(material|fabric|cotton|wool|merino|linen|leather|care|wash|ingredients|gsm)\b", re.I)
_REVIEW_INTENT_RE = re.compile(r"\b(reviews?|rating|ratings|feedback|runs\s+small|runs\s+large)\b", re.I)
_COMPARE_RE = re.compile(r"\b(compare|versus|vs\.?|difference)\b", re.I)

_STOPWORDS = frozenset({
    "the", "and", "for", "with", "what", "how", "does", "are", "is", "can",
    "buy", "right", "now", "there", "show", "me", "in", "on", "of", "to", "a",
    "an", "available", "availability", "stock", "price", "coming", "soon",
})


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    product_id: str
    product_slug: str
    doc_type: str
    department_slug: str
    category_slug: str
    approval_status: str
    title: str
    content: str
    score: float
    source_table: str
    source_id: str


@dataclass(frozen=True)
class QueryIntent:
    preferred_doc_type: str | None
    is_comparison: bool


def classify_query_intent(query: str) -> QueryIntent:
    """Deterministically classify query intent for doc_type boosting."""
    is_cmp = bool(_COMPARE_RE.search(query))
    if _REVIEW_INTENT_RE.search(query):
        return QueryIntent(preferred_doc_type="product_reviews", is_comparison=is_cmp)
    if _FIT_INTENT_RE.search(query):
        return QueryIntent(preferred_doc_type="product_fit_sizing", is_comparison=is_cmp)
    if _MATERIAL_INTENT_RE.search(query):
        return QueryIntent(preferred_doc_type="product_material_care", is_comparison=is_cmp)
    return QueryIntent(preferred_doc_type="product_overview", is_comparison=is_cmp)


def _extract_meaningful_terms(query: str) -> list[str]:
    terms = [t for t in _FTS_TERM_RE.findall(query.lower()) if t not in _STOPWORDS]
    return list(dict.fromkeys(terms))[:12]


def _build_fts_match_query(query: str) -> str:
    terms = _extract_meaningful_terms(query)
    if not terms:
        terms = list(dict.fromkeys(_FTS_TERM_RE.findall(query.lower())))[:12]
    if not terms:
        return ""
    return " OR ".join(f'"{t}"' for t in terms)


async def hybrid_retrieve(
    db: AsyncSession,
    *,
    query: str,
    limit: int = 5,
    department_slug: str | None = None,
    in_stock_only: bool = False,
    min_score: float = 0.012,
) -> list[RetrievedChunk]:
    """Perform metadata-filtered hybrid FTS5 + semantic RRF retrieval with reranking."""
    intent = classify_query_intent(query)

    stmt = (
        select(RagChunk, RagDocument)
        .join(RagDocument, RagChunk.document_id == RagDocument.id)
        .where(
            RagDocument.is_active.is_(True),
            RagDocument.approval_status.in_(("APPROVED", "COMING_SOON")),
        )
    )
    if department_slug:
        stmt = stmt.where(RagDocument.department_slug == department_slug)

    rows = (await db.execute(stmt)).all()
    if not rows:
        return []

    in_stock_product_ids: set[str] | None = None
    if in_stock_only:
        prod_rows = (
            await db.execute(
                select(Product)
                .options(selectinload(Product.variants))
                .where(
                    Product.is_active.is_(True),
                    Product.approval_status == "APPROVED",
                )
            )
        ).scalars().unique().all()
        in_stock_product_ids = {
            p.id
            for p in prod_rows
            if any(v.is_active and v.stock_quantity > 0 for v in (p.variants or []))
        }

    # 1. FTS5 BM25 lexical ranking
    fts_ranks: dict[str, int] = {}
    fts_query = _build_fts_match_query(query)
    if fts_query:
        try:
            fts_res = (
                await db.execute(
                    text(
                        "SELECT chunk_id, bm25(rag_chunks_fts) AS rank "
                        "FROM rag_chunks_fts "
                        "WHERE rag_chunks_fts MATCH :q "
                        "ORDER BY rank ASC LIMIT 50"
                    ),
                    {"q": fts_query},
                )
            ).all()
            for rank_idx, (cid, _bm25) in enumerate(fts_res):
                fts_ranks[str(cid)] = rank_idx + 1
        except Exception:
            fts_ranks = {}

    # 2. Semantic dense cosine ranking
    q_vec, _prov, _model = embed_query_text(query)
    semantic_scores: list[tuple[str, float, RagChunk, RagDocument]] = []
    for chunk, doc in rows:
        if in_stock_product_ids is not None and doc.source_id not in in_stock_product_ids:
            continue
        try:
            c_vec = json.loads(chunk.embedding_json)
        except ValueError:
            c_vec = []
        sim = cosine_similarity(q_vec, c_vec)
        semantic_scores.append((chunk.id, sim, chunk, doc))

    semantic_scores.sort(key=lambda x: x[1], reverse=True)
    sem_ranks = {item[0]: idx + 1 for idx, item in enumerate(semantic_scores[:50])}

    # 3. Weighted RRF (rrf_k=40, w_bm25=1.25, w_sem=0.85) + Lightweight Reranker
    q_lower = query.lower()
    meaningful = _extract_meaningful_terms(query)
    rrf_k = 40.0
    w_bm25 = 1.25
    w_sem = 0.85

    fused: list[RetrievedChunk] = []
    for cid, sim, chunk, doc in semantic_scores:
        if cid not in fts_ranks and sim < 0.34:
            continue

        rrf = 0.0
        if cid in fts_ranks:
            rrf += w_bm25 / (rrf_k + fts_ranks[cid])
        if cid in sem_ranks:
            rrf += w_sem / (rrf_k + sem_ranks[cid])

        if rrf < min_score:
            continue

        # Reranker stage: exact product phrase match, term coverage, & intent doc_type alignment
        slug_phrase = doc.product_slug.replace("-", " ")
        if slug_phrase in q_lower:
            rrf += 0.08
        if meaningful:
            haystack = f"{chunk.title} {chunk.content}".lower()
            matched_terms = sum(1 for t in meaningful if t in haystack)
            coverage = matched_terms / len(meaningful)
            rrf += 0.03 * coverage
        if intent.preferred_doc_type and doc.doc_type == intent.preferred_doc_type:
            rrf += 0.015
        if sim >= 0.30:
            rrf += 0.01 * sim

        fused.append(
            RetrievedChunk(
                chunk_id=chunk.id,
                document_id=doc.id,
                product_id=doc.source_id,
                product_slug=doc.product_slug,
                doc_type=doc.doc_type,
                department_slug=doc.department_slug,
                category_slug=doc.category_slug,
                approval_status=doc.approval_status,
                title=chunk.title,
                content=chunk.content,
                score=round(rrf, 6),
                source_table=doc.source_table,
                source_id=doc.source_id,
            )
        )

    fused.sort(key=lambda c: c.score, reverse=True)
    if not fused:
        return []

    # 4. Adaptive relative score cutoff to prevent weak false positives on specific queries
    top_score = fused[0].score
    if not intent.is_comparison and top_score >= 0.09:
        cutoff = 0.55 * top_score
        filtered = [c for c in fused if c.score >= cutoff]
        return filtered[:limit]

    return fused[:limit]
