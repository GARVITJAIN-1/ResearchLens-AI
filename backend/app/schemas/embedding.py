"""Pydantic schemas for embedding models, Qdrant collections, status, and experiments."""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import EmbeddingStatus, ProcessingStatus


class EmbeddingModelInfo(BaseModel):
    """Metadata describing a supported embedding model and its Qdrant collection."""

    model_name: str
    short_name: str
    model_version: str
    provider: str = "gemini"
    dimension: int
    normalize_embeddings: bool
    passage_prefix: str
    query_prefix: str
    max_seq_length: int
    collection_name: str
    description: str


class EmbeddingModelsResponse(BaseModel):
    """List of available embedding models and current default."""

    default_model: str
    models: list[EmbeddingModelInfo]


class EmbeddingGenerateRequest(BaseModel):
    """Request payload for generating or rebuilding embeddings for a document."""

    model_name: str | None = None
    batch_size: int | None = Field(default=None, ge=1, le=256)


class DocumentEmbeddingStatusResponse(BaseModel):
    """Per-document embedding status and Qdrant vector telemetry."""

    document_id: uuid.UUID
    processing_status: ProcessingStatus
    embedding_status: EmbeddingStatus
    embedding_model: str | None = None
    embedding_collection: str | None = None
    embedded_chunks_count: int
    total_chunks: int
    embedding_error: str | None = None
    embedded_at: datetime | None = None
    qdrant_vector_count: int | None = None


class EmbeddingExperimentResponse(BaseModel):
    """Persisted experiment configuration and execution telemetry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID | None = None
    embedding_model: str
    model_version: str
    collection_name: str
    chunking_config: dict[str, Any] = Field(default_factory=dict)
    num_documents: int
    num_chunks: int
    embedding_time_seconds: float
    total_vector_count: int
    hardware_info: dict[str, Any] = Field(default_factory=dict)
    status: str
    error_message: str | None = None
    created_at: datetime


class EmbeddingOperationResponse(BaseModel):
    """Response returned after generating or rebuilding document embeddings."""

    document: DocumentEmbeddingStatusResponse
    experiment: EmbeddingExperimentResponse


class CollectionStatusResponse(BaseModel):
    """Health and dimension validation status for a single Qdrant collection."""

    collection_name: str
    model_name: str
    expected_dimension: int
    exists: bool
    actual_dimension: int | None = None
    dimension_valid: bool | None = None
    vectors_count: int
    status: str


class CollectionsListResponse(BaseModel):
    """Overview of all registered model collections in Qdrant."""

    qdrant_connected: bool
    connection_mode: str
    error: str | None = None
    collections: list[CollectionStatusResponse] = Field(default_factory=list)


class EmbeddingServiceStatusResponse(BaseModel):
    """Overall embedding engine, Qdrant connectivity, and experiment summary."""

    qdrant_connected: bool
    qdrant_mode: str
    qdrant_error: str | None = None
    default_model: str
    hardware: dict[str, Any] = Field(default_factory=dict)
    total_documents: int
    eligible_documents: int
    embedded_documents: int
    total_embedded_vectors: int
    recent_experiments: list[EmbeddingExperimentResponse] = Field(default_factory=list)
