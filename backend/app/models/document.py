"""Document ORM model for uploaded research papers, metadata, and ingestion state."""

from datetime import datetime
from enum import StrEnum
from typing import Any
import uuid

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ProcessingStatus(StrEnum):
    """Lifecycle status of an ingested research document."""

    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    NEEDS_OCR = "NEEDS_OCR"


class EmbeddingStatus(StrEnum):
    """Lifecycle status of vector embedding generation for a document."""

    NOT_STARTED = "NOT_STARTED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


# Backward-compatible alias from Phase 1
DocumentStatus = ProcessingStatus


class Document(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Research document metadata and processing state persisted in PostgreSQL."""

    __tablename__ = "documents"

    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    file_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/pdf", nullable=False)

    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    authors: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    publication_year: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)

    total_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_chunks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus, native_enum=False, length=32),
        default=ProcessingStatus.UPLOADED,
        nullable=False,
        index=True,
    )
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    embedding_status: Mapped[EmbeddingStatus] = mapped_column(
        Enum(EmbeddingStatus, native_enum=False, length=32),
        default=EmbeddingStatus.NOT_STARTED,
        nullable=False,
        index=True,
    )
    embedding_model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    embedding_collection: Mapped[str | None] = mapped_column(String(255), nullable=True)
    embedded_chunks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped["User | None"] = relationship(back_populates="documents")  # type: ignore[name-defined]
    chunks: Mapped[list["DocumentChunk"]] = relationship(  # type: ignore[name-defined]
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="DocumentChunk.chunk_index",
    )
    experiments: Mapped[list["EmbeddingExperiment"]] = relationship(  # type: ignore[name-defined]
        back_populates="document",
        cascade="save-update, merge",
    )
