"""Embedding model registry, vector generation, rebuild, and Qdrant collection routes."""

from functools import lru_cache
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import QdrantVectorStore
from app.schemas.embedding import (
    CollectionsListResponse,
    DocumentEmbeddingStatusResponse,
    EmbeddingGenerateRequest,
    EmbeddingModelsResponse,
    EmbeddingOperationResponse,
    EmbeddingServiceStatusResponse,
)
from app.services.embedding_workflow import (
    embed_document,
    get_collections_status,
    get_document_embedding_status,
    get_embedding_service_status,
    list_supported_models_payload,
)

router = APIRouter(prefix="/embeddings", tags=["Embeddings"])


@lru_cache(maxsize=1)
def _cached_embedding_service() -> EmbeddingService:
    return EmbeddingService(get_settings())


@lru_cache(maxsize=1)
def _cached_vector_store() -> QdrantVectorStore:
    return QdrantVectorStore(get_settings())


def get_embedding_service(settings: Settings = Depends(get_settings)) -> EmbeddingService:
    """Provide an EmbeddingService instance (overridable in tests)."""
    if settings is get_settings():
        return _cached_embedding_service()
    return EmbeddingService(settings)


def get_vector_store(settings: Settings = Depends(get_settings)) -> QdrantVectorStore:
    """Provide a QdrantVectorStore configured from Settings (overridable in tests)."""
    if settings is get_settings():
        return _cached_vector_store()
    return QdrantVectorStore(settings)


@router.get(
    "/models",
    response_model=EmbeddingModelsResponse,
    summary="List supported embedding models and centralized specifications",
)
def get_embedding_models(
    settings: Settings = Depends(get_settings),
) -> EmbeddingModelsResponse:
    """Return active cloud embedding models, dimensions, prefixes, and collection names."""
    return list_supported_models_payload(settings)


@router.get(
    "/status",
    response_model=EmbeddingServiceStatusResponse,
    summary="Get embedding service, Qdrant connectivity, hardware, and experiment summary",
)
def get_embeddings_status(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
) -> EmbeddingServiceStatusResponse:
    """Return Qdrant reachability, hardware details, vector totals, and recent experiments."""
    return get_embedding_service_status(
        db=db,
        settings=settings,
        embedding_service=embedding_service,
        vector_store=vector_store,
    )


@router.get(
    "/collections",
    response_model=CollectionsListResponse,
    summary="Inspect Qdrant collections and validate vector dimensions",
)
def get_qdrant_collections(
    vector_store: QdrantVectorStore = Depends(get_vector_store),
) -> CollectionsListResponse:
    """Inspect Qdrant collection status and verify dimensions match model specs."""
    return get_collections_status(vector_store)


@router.post(
    "/documents/{document_id}/generate",
    response_model=EmbeddingOperationResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate embeddings for an ingested document and store in Qdrant",
)
def generate_document_embeddings(
    document_id: uuid.UUID,
    payload: EmbeddingGenerateRequest | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
) -> EmbeddingOperationResponse:
    """Generate chunk embeddings for an eligible document and upsert into Qdrant."""
    return embed_document(
        db=db,
        document_id=document_id,
        settings=settings,
        embedding_service=embedding_service,
        vector_store=vector_store,
        model_name=payload.model_name if payload else None,
        batch_size=payload.batch_size if payload else None,
        is_rebuild=False,
    )


@router.post(
    "/documents/{document_id}/rebuild",
    response_model=EmbeddingOperationResponse,
    status_code=status.HTTP_200_OK,
    summary="Re-embed an ingested document using a selected embedding model",
)
def rebuild_document_embeddings(
    document_id: uuid.UUID,
    payload: EmbeddingGenerateRequest | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
) -> EmbeddingOperationResponse:
    """Re-embed document chunks without destroying existing vectors if generation fails."""
    return embed_document(
        db=db,
        document_id=document_id,
        settings=settings,
        embedding_service=embedding_service,
        vector_store=vector_store,
        model_name=payload.model_name if payload else None,
        batch_size=payload.batch_size if payload else None,
        is_rebuild=True,
    )


@router.get(
    "/documents/{document_id}/status",
    response_model=DocumentEmbeddingStatusResponse,
    summary="Get per-document embedding status and vector count",
)
def get_single_document_embedding_status(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
) -> DocumentEmbeddingStatusResponse:
    """Return embedding status, model, collection, and Qdrant vector count for a document."""
    return get_document_embedding_status(
        db=db,
        document_id=document_id,
        vector_store=vector_store,
    )
