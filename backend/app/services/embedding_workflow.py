"""Embedding workflow service orchestrating PostgreSQL chunks, model inference, Qdrant, and experiments."""

from datetime import datetime, timezone
import logging
import threading
import time
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, BadRequestError, ConflictError, ResourceNotFoundError
from app.models.document import Document, EmbeddingStatus, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from app.models.embedding_experiment import EmbeddingExperiment
from app.rag.embeddings import EmbeddingService
from app.rag.models_registry import get_collection_name, list_embedding_models
from app.rag.vector_store import (
    QdrantVectorStore,
    build_vector_payload,
    generate_point_id,
)
from app.schemas.embedding import (
    CollectionsListResponse,
    CollectionStatusResponse,
    DocumentEmbeddingStatusResponse,
    EmbeddingExperimentResponse,
    EmbeddingModelInfo,
    EmbeddingModelsResponse,
    EmbeddingOperationResponse,
    EmbeddingServiceStatusResponse,
)

logger = logging.getLogger(__name__)

_embedding_lock = threading.Lock()
_active_embedding_docs: set[uuid.UUID] = set()


def _acquire_embedding_slot(document_id: uuid.UUID) -> bool:
    with _embedding_lock:
        if document_id in _active_embedding_docs:
            return False
        _active_embedding_docs.add(document_id)
        return True


def _release_embedding_slot(document_id: uuid.UUID) -> None:
    with _embedding_lock:
        _active_embedding_docs.discard(document_id)


def list_supported_models_payload(settings: Settings) -> EmbeddingModelsResponse:
    """Return all supported embedding models with computed Qdrant collection names."""
    items = [
        EmbeddingModelInfo(
            model_name=spec.model_name,
            short_name=spec.short_name,
            model_version=spec.model_version,
            provider=spec.provider,
            dimension=spec.dimension,
            normalize_embeddings=spec.normalize_embeddings,
            passage_prefix=spec.passage_prefix,
            query_prefix=spec.query_prefix,
            max_seq_length=spec.max_seq_length,
            collection_name=get_collection_name(
                spec.model_name,
                prefix=settings.QDRANT_COLLECTION_PREFIX,
            ),
            description=spec.description,
        )
        for spec in list_embedding_models()
    ]
    return EmbeddingModelsResponse(
        default_model=settings.resolved_embedding_model,
        models=items,
    )


def get_document_embedding_status(
    *,
    db: Session,
    document_id: uuid.UUID,
    vector_store: QdrantVectorStore,
) -> DocumentEmbeddingStatusResponse:
    """Return per-document embedding state and live Qdrant vector count when reachable."""
    doc = db.get(Document, document_id)
    if doc is None:
        raise ResourceNotFoundError(
            f"Document '{document_id}' not found.",
            details={"document_id": str(document_id)},
        )

    qdrant_count: int | None = None
    if doc.embedding_collection:
        try:
            qdrant_count = vector_store.count_document_vectors(
                collection_name=doc.embedding_collection,
                document_id=doc.id,
            )
        except AppError:
            qdrant_count = None

    return DocumentEmbeddingStatusResponse(
        document_id=doc.id,
        processing_status=doc.processing_status,
        embedding_status=doc.embedding_status,
        embedding_model=doc.embedding_model,
        embedding_collection=doc.embedding_collection,
        embedded_chunks_count=doc.embedded_chunks_count,
        total_chunks=doc.total_chunks,
        embedding_error=doc.embedding_error,
        embedded_at=doc.embedded_at,
        qdrant_vector_count=qdrant_count,
    )


def get_collections_status(vector_store: QdrantVectorStore) -> CollectionsListResponse:
    """Inspect all registered model collections in Qdrant gracefully."""
    connected, infos, err = vector_store.inspect_collections()
    return CollectionsListResponse(
        qdrant_connected=connected,
        connection_mode=vector_store.connection_mode,
        error=err,
        collections=[
            CollectionStatusResponse(
                collection_name=info.collection_name,
                model_name=info.model_name,
                expected_dimension=info.expected_dimension,
                exists=info.exists,
                actual_dimension=info.actual_dimension,
                dimension_valid=info.dimension_valid,
                vectors_count=info.vectors_count,
                status=info.status,
            )
            for info in infos
        ],
    )


def get_embedding_service_status(
    *,
    db: Session,
    settings: Settings,
    embedding_service: EmbeddingService,
    vector_store: QdrantVectorStore,
) -> EmbeddingServiceStatusResponse:
    """Summarize Qdrant health, hardware info, document vector stats, and recent experiments."""
    connected, qdrant_err = vector_store.check_health()

    total_docs = int(db.scalar(select(func.count()).select_from(Document)) or 0)
    eligible_docs = int(
        db.scalar(
            select(func.count())
            .select_from(Document)
            .where(Document.processing_status == ProcessingStatus.COMPLETED)
            .where(Document.total_chunks > 0)
        )
        or 0
    )
    embedded_docs = int(
        db.scalar(
            select(func.count())
            .select_from(Document)
            .where(Document.embedding_status == EmbeddingStatus.COMPLETED)
        )
        or 0
    )
    total_vectors = int(
        db.scalar(select(func.coalesce(func.sum(Document.embedded_chunks_count), 0))) or 0
    )

    experiments = list(
        db.scalars(
            select(EmbeddingExperiment)
            .order_by(EmbeddingExperiment.created_at.desc())
            .limit(10)
        ).all()
    )

    return EmbeddingServiceStatusResponse(
        qdrant_connected=connected,
        qdrant_mode=vector_store.connection_mode,
        qdrant_error=qdrant_err,
        default_model=settings.resolved_embedding_model,
        hardware=embedding_service.get_hardware_info(),
        total_documents=total_docs,
        eligible_documents=eligible_docs,
        embedded_documents=embedded_docs,
        total_embedded_vectors=total_vectors,
        recent_experiments=[
            EmbeddingExperimentResponse.model_validate(exp) for exp in experiments
        ],
    )


def embed_document(
    *,
    db: Session,
    document_id: uuid.UUID,
    settings: Settings,
    embedding_service: EmbeddingService,
    vector_store: QdrantVectorStore,
    model_name: str | None = None,
    batch_size: int | None = None,
    is_rebuild: bool = False,
) -> EmbeddingOperationResponse:
    """Generate/rebuild embeddings for an ingested document and store them in Qdrant."""
    provider = embedding_service.get_provider(model_name)
    spec = provider.spec
    resolved_batch_size = batch_size or settings.EMBEDDING_BATCH_SIZE
    target_collection = vector_store.collection_name_for_model(spec.model_name)

    doc = db.get(Document, document_id)
    if doc is None:
        raise ResourceNotFoundError(
            f"Document '{document_id}' not found.",
            details={"document_id": str(document_id)},
        )

    if doc.processing_status != ProcessingStatus.COMPLETED:
        raise ConflictError(
            f"Document must finish ingestion (COMPLETED) before embedding. Current status: {doc.processing_status}.",
            code="DOCUMENT_NOT_INGESTED",
            details={"document_id": str(document_id), "processing_status": doc.processing_status},
        )

    chunks = list(
        db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == doc.id)
            .order_by(DocumentChunk.chunk_index.asc())
        ).all()
    )
    if not chunks:
        raise BadRequestError(
            "Document has zero extracted chunks available for embedding.",
            code="NO_CHUNKS_TO_EMBED",
            details={"document_id": str(document_id)},
        )

    if not _acquire_embedding_slot(doc.id):
        raise ConflictError(
            "Embeddings are already being generated for this document.",
            code="EMBEDDING_IN_PROGRESS",
            details={"document_id": str(doc.id)},
        )

    # Snapshot prior embedding metadata so existing vectors & metadata stay safe if rebuild fails.
    prev_status = doc.embedding_status
    prev_model = doc.embedding_model
    prev_collection = doc.embedding_collection
    prev_count = doc.embedded_chunks_count
    prev_embedded_at = doc.embedded_at

    hardware_info = embedding_service.get_hardware_info()
    chunking_config = dict((doc.metadata_json or {}).get("chunking_config") or {})
    start_time = time.perf_counter()

    try:
        doc.embedding_status = EmbeddingStatus.PROCESSING
        doc.embedding_error = None
        db.commit()

        texts = [chunk.content for chunk in chunks]
        if hasattr(provider, "embed_passages_with_telemetry"):
            vectors, provider_telemetry = provider.embed_passages_with_telemetry(
                texts,
                batch_size=resolved_batch_size,
            )
        else:
            vectors = provider.embed_passages(texts, batch_size=resolved_batch_size)
            provider_telemetry = {
                "provider": getattr(provider, "provider_name", spec.provider),
                "model": spec.model_name,
                "dimension": spec.dimension,
                "api_latency_seconds": round(time.perf_counter() - start_time, 4),
                "batches": max(1, (len(texts) + resolved_batch_size - 1) // resolved_batch_size),
                "token_count": sum(max(0, chunk.token_count) for chunk in chunks),
                "billable_character_count": sum(len(chunk.content) for chunk in chunks),
                "truncated_chunks": 0,
            }
        if len(vectors) != len(chunks):
            raise AppError(
                f"Expected {len(chunks)} embedding vectors but generated {len(vectors)}.",
                code="EMBEDDING_COUNT_MISMATCH",
                status_code=500,
            )

        points: list[tuple[str, list[float], dict]] = []
        for chunk, vector in zip(chunks, vectors):
            point_id = generate_point_id(doc.id, chunk.id, spec.model_name)
            payload = build_vector_payload(
                point_id=point_id,
                document_id=doc.id,
                chunk_id=chunk.id,
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                title=doc.title,
                section_name=chunk.section_name,
                embedding_model=spec.model_name,
                metadata={
                    "original_filename": doc.original_filename,
                    "publication_year": doc.publication_year,
                    "character_count": chunk.character_count,
                    "token_count": chunk.token_count,
                },
            )
            points.append((point_id, vector, payload))

        # Upsert into target Qdrant collection BEFORE removing any prior model's vectors.
        collection_name = vector_store.upsert_points(spec=spec, points=points)

        if is_rebuild and prev_collection and prev_collection != collection_name:
            try:
                vector_store.delete_document_vectors(
                    collection_name=prev_collection,
                    document_id=doc.id,
                )
            except AppError as cleanup_exc:
                logger.warning(
                    "Failed cleaning up previous collection vectors after successful rebuild",
                    extra={
                        "extra_fields": {
                            "document_id": str(doc.id),
                            "previous_collection": prev_collection,
                            "error": cleanup_exc.message,
                        }
                    },
                )

        elapsed = round(time.perf_counter() - start_time, 4)
        now = datetime.now(timezone.utc)
        post_hardware_info = {
            **embedding_service.get_hardware_info(),
            "provider": provider_telemetry.get("provider", spec.provider),
            "model": spec.model_name,
            "dimension": provider_telemetry.get("dimension", spec.dimension),
            "api_latency_seconds": provider_telemetry.get("api_latency_seconds", elapsed),
            "avg_chunk_latency_ms": round((elapsed / len(chunks)) * 1000, 2) if chunks else 0.0,
            "token_usage": {
                "token_count": int(provider_telemetry.get("token_count", 0) or 0),
                "chunk_estimated_tokens": sum(max(0, int(chunk.token_count or 0)) for chunk in chunks),
                "billable_character_count": int(
                    provider_telemetry.get("billable_character_count", 0) or 0
                ),
                "truncated_chunks": int(provider_telemetry.get("truncated_chunks", 0) or 0),
                "batches": int(provider_telemetry.get("batches", 0) or 0),
            },
        }

        doc.embedding_status = EmbeddingStatus.COMPLETED
        doc.embedding_model = spec.model_name
        doc.embedding_collection = collection_name
        doc.embedded_chunks_count = len(points)
        doc.embedding_error = None
        doc.embedded_at = now

        experiment = EmbeddingExperiment(
            document_id=doc.id,
            embedding_model=spec.model_name,
            model_version=spec.model_version,
            collection_name=collection_name,
            chunking_config=chunking_config,
            num_documents=1,
            num_chunks=len(chunks),
            embedding_time_seconds=elapsed,
            total_vector_count=len(points),
            hardware_info=post_hardware_info,
            status="COMPLETED",
        )
        db.add(experiment)
        db.commit()
        db.refresh(doc)
        db.refresh(experiment)

        logger.info(
            "Document embeddings generated",
            extra={
                "extra_fields": {
                    "document_id": str(doc.id),
                    "provider": post_hardware_info["provider"],
                    "model_name": spec.model_name,
                    "dimension": spec.dimension,
                    "collection_name": collection_name,
                    "vector_count": len(points),
                    "elapsed_seconds": elapsed,
                    "token_count": post_hardware_info["token_usage"]["token_count"],
                }
            },
        )

        return EmbeddingOperationResponse(
            document=DocumentEmbeddingStatusResponse(
                document_id=doc.id,
                processing_status=doc.processing_status,
                embedding_status=doc.embedding_status,
                embedding_model=doc.embedding_model,
                embedding_collection=doc.embedding_collection,
                embedded_chunks_count=doc.embedded_chunks_count,
                total_chunks=doc.total_chunks,
                embedding_error=doc.embedding_error,
                embedded_at=doc.embedded_at,
                qdrant_vector_count=len(points),
            ),
            experiment=EmbeddingExperimentResponse.model_validate(experiment),
        )

    except Exception as exc:
        db.rollback()
        elapsed = round(time.perf_counter() - start_time, 4)
        error_msg = exc.message if isinstance(exc, AppError) else str(exc)

        doc_reload = db.get(Document, document_id)
        if doc_reload is not None:
            if prev_model and prev_collection and prev_status == EmbeddingStatus.COMPLETED:
                # Preserve previous working embedding state and vectors intact on rebuild failure.
                doc_reload.embedding_status = prev_status
                doc_reload.embedding_model = prev_model
                doc_reload.embedding_collection = prev_collection
                doc_reload.embedded_chunks_count = prev_count
                doc_reload.embedded_at = prev_embedded_at
            else:
                doc_reload.embedding_status = EmbeddingStatus.FAILED
            doc_reload.embedding_error = error_msg[:2000]

        failed_experiment = EmbeddingExperiment(
            document_id=document_id,
            embedding_model=spec.model_name,
            model_version=spec.model_version,
            collection_name=target_collection,
            chunking_config=chunking_config,
            num_documents=1,
            num_chunks=len(chunks),
            embedding_time_seconds=elapsed,
            total_vector_count=0,
            hardware_info=hardware_info,
            status="FAILED",
            error_message=error_msg[:2000],
        )
        db.add(failed_experiment)
        db.commit()
        raise
    finally:
        _release_embedding_slot(document_id)
