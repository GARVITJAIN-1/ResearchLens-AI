"""Authoritative Neon PostgreSQL chunk hydration service for Phase 9 RAG."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
import logging
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import DatabaseConnectionError
from app.models.document import Document, EmbeddingStatus, ProcessingStatus
from app.models.document_chunk import DocumentChunk

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RetrievalCandidate:
    """Ranked candidate chunk identifier and retrieval provenance prior to DB hydration."""

    chunk_id: str
    document_id: str | None = None
    retrieval_sources: tuple[str, ...] = ()
    dense_score: float | None = None
    dense_rank: int | None = None
    bm25_score: float | None = None
    bm25_rank: int | None = None
    rrf_score: float | None = None


@dataclass(frozen=True)
class HydratedChunk:
    """Authoritative PostgreSQL chunk paired with parent paper provenance and retrieval scores."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    page_number: int
    section_name: str | None
    content: str
    document_title: str | None
    original_filename: str
    authors: list[str] | None
    publication_year: int | None
    metadata: dict[str, Any] = field(default_factory=dict)
    retrieval_sources: list[str] = field(default_factory=list)
    dense_score: float | None = None
    dense_rank: int | None = None
    bm25_score: float | None = None
    bm25_rank: int | None = None
    rrf_score: float | None = None


def _sanitize_chunk_metadata(
    chunk_metadata: dict[str, Any] | None,
    doc: Document,
) -> dict[str, Any]:
    """Build safe metadata payload without leaking internal storage paths."""
    safe_meta = dict(chunk_metadata or {})
    safe_meta.pop("storage_path", None)
    safe_meta.setdefault("total_pages", doc.total_pages)
    return safe_meta


class ChunkHydrationService:
    """Batch-hydrates ranked retrieval candidates from Neon PostgreSQL."""

    def hydrate(
        self,
        *,
        db: Session,
        candidates: Sequence[RetrievalCandidate],
        allowed_document_ids: Sequence[uuid.UUID] | None = None,
        actor_user_id: uuid.UUID | None = None,
        require_embedded: bool = True,
    ) -> list[HydratedChunk]:
        """Fetch authoritative chunk content and document provenance in one batch query.

        Enforces:
        - Never fetches chunk text from Qdrant payloads.
        - Never turns empty ``allowed_document_ids=[]`` into unrestricted hydration.
        - Filters to ``ProcessingStatus.COMPLETED`` (and ``EmbeddingStatus.COMPLETED``
          when ``require_embedded`` is True) and matches ``owner_id == actor_user_id``.
        - Preserves candidate ranking order and discards missing/orphaned/out-of-scope chunks.
        """
        if not candidates:
            return []

        if allowed_document_ids is not None and len(allowed_document_ids) == 0:
            return []

        allowed_set = set(allowed_document_ids) if allowed_document_ids is not None else None

        unique_uuids: list[uuid.UUID] = []
        unique_set: set[uuid.UUID] = set()
        parsed_candidates: list[tuple[uuid.UUID, RetrievalCandidate]] = []
        for candidate in candidates:
            raw_cid = str(candidate.chunk_id or "").strip()
            if not raw_cid:
                continue
            try:
                cid_uuid = uuid.UUID(raw_cid)
            except ValueError:
                logger.warning(
                    "Discarding malformed chunk UUID from retrieval candidates",
                    extra={"extra_fields": {"chunk_id": raw_cid[:64]}},
                )
                continue
            parsed_candidates.append((cid_uuid, candidate))
            if cid_uuid not in unique_set:
                unique_set.add(cid_uuid)
                unique_uuids.append(cid_uuid)

        if not unique_uuids:
            return []

        stmt = (
            select(DocumentChunk, Document)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(DocumentChunk.id.in_(unique_uuids))
            .where(Document.processing_status == ProcessingStatus.COMPLETED)
            .where(Document.owner_id == actor_user_id)
        )
        if require_embedded:
            stmt = stmt.where(Document.embedding_status == EmbeddingStatus.COMPLETED)
        if allowed_set is not None:
            stmt = stmt.where(Document.id.in_(allowed_set))

        try:
            rows = db.execute(stmt).all()
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                "Failed to hydrate retrieved chunks from PostgreSQL.",
                details={"error_type": type(exc).__name__},
            ) from exc

        hydrated_lookup: dict[uuid.UUID, tuple[DocumentChunk, Document]] = {
            chunk.id: (chunk, doc) for chunk, doc in rows
        }

        hydrated: list[HydratedChunk] = []
        seen_hydrated: set[uuid.UUID] = set()
        for cid_uuid, candidate in parsed_candidates:
            if cid_uuid in seen_hydrated:
                continue
            pair = hydrated_lookup.get(cid_uuid)
            if pair is None:
                continue
            chunk, doc = pair

            # Guard against mismatched vector-store document_id payloads.
            if candidate.document_id is not None and str(doc.id) != str(candidate.document_id).strip():
                logger.warning(
                    "Discarding chunk with mismatched candidate document_id",
                    extra={
                        "extra_fields": {
                            "chunk_id": str(chunk.id),
                            "db_document_id": str(doc.id),
                            "candidate_document_id": str(candidate.document_id),
                        }
                    },
                )
                continue

            if allowed_set is not None and doc.id not in allowed_set:
                continue

            if not (chunk.content or "").strip():
                continue

            seen_hydrated.add(cid_uuid)

            hydrated.append(
                HydratedChunk(
                    chunk_id=chunk.id,
                    document_id=doc.id,
                    chunk_index=int(chunk.chunk_index),
                    page_number=int(chunk.page_number),
                    section_name=chunk.section_name,
                    content=chunk.content,
                    document_title=doc.title,
                    original_filename=doc.original_filename,
                    authors=list(doc.authors) if isinstance(doc.authors, list) else None,
                    publication_year=doc.publication_year,
                    metadata=_sanitize_chunk_metadata(chunk.chunk_metadata, doc),
                    retrieval_sources=list(candidate.retrieval_sources),
                    dense_score=candidate.dense_score,
                    dense_rank=candidate.dense_rank,
                    bm25_score=candidate.bm25_score,
                    bm25_rank=candidate.bm25_rank,
                    rrf_score=candidate.rrf_score,
                )
            )

        return hydrated
