"""EmbeddingExperiment ORM model recording reproducible embedding configuration runs."""

from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPrimaryKeyMixin


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EmbeddingExperiment(UUIDPrimaryKeyMixin, Base):
    """Audit record of an embedding generation run across model, chunking, and hardware."""

    __tablename__ = "embedding_experiments"

    document_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    embedding_model: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    collection_name: Mapped[str] = mapped_column(String(255), nullable=False)
    chunking_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    num_documents: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    num_chunks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding_time_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_vector_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hardware_info: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="COMPLETED", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
        index=True,
    )

    document: Mapped["Document | None"] = relationship(back_populates="experiments")  # type: ignore[name-defined]
