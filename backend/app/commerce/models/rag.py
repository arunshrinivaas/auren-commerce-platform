"""Grounded RAG document and chunk ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class RagDocument(CommerceBase):
    """Normalized source document tracked with SHA-256 hash for incremental reindexing."""

    __tablename__ = "rag_documents"
    __table_args__ = (
        UniqueConstraint(
            "source_table",
            "source_id",
            "doc_type",
            name="uq_rag_doc_source",
        ),
        Index(
            "ix_rag_documents_dept",
            "department_slug",
            "approval_status",
            "is_active",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    source_table: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    product_slug: Mapped[str] = mapped_column(String(140), nullable=False, index=True)
    doc_type: Mapped[str] = mapped_column(String(48), nullable=False)
    department_slug: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    category_slug: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    approval_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="APPROVED"
    )
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    indexed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    chunks: Mapped[list["RagChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="RagChunk.chunk_index",
    )


class RagChunk(CommerceBase):
    """Chunked, embedded product knowledge segment linked to its authoritative source."""

    __tablename__ = "rag_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("rag_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    embedding_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    embedding_provider: Mapped[str] = mapped_column(
        String(48), nullable=False, default="local_hash"
    )
    embedding_model: Mapped[str] = mapped_column(
        String(80), nullable=False, default="auren-local-v1"
    )
    embedding_dim: Mapped[int] = mapped_column(Integer, nullable=False, default=256)
    token_estimate: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    document: Mapped["RagDocument"] = relationship(back_populates="chunks")
