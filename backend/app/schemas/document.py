"""Pydantic schemas for research documents, chunks, uploads, and reprocessing."""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.document import EmbeddingStatus, ProcessingStatus
from app.schemas.common import PaginationMeta


class DocumentResponse(BaseModel):
    """Public document representation (never exposes internal storage_path)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID | None = None
    filename: str
    original_filename: str
    file_hash: str
    file_size: int
    mime_type: str
    title: str | None = None
    authors: list[str] | None = None
    publication_year: int | None = None
    abstract: str | None = None
    total_pages: int
    total_chunks: int
    processing_status: ProcessingStatus
    processing_error: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    embedding_status: EmbeddingStatus = EmbeddingStatus.NOT_STARTED
    embedding_model: str | None = None
    embedding_collection: str | None = None
    embedded_chunks_count: int = 0
    embedding_error: str | None = None
    embedded_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    """Paginated list of research documents."""

    items: list[DocumentResponse]
    pagination: PaginationMeta


class DocumentChunkResponse(BaseModel):
    """Public chunk representation preserving page-level provenance."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    page_number: int
    section_name: str | None = None
    content: str
    character_count: int
    token_count: int
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias="chunk_metadata",
    )
    created_at: datetime


class DocumentChunkListResponse(BaseModel):
    """Paginated list of chunks belonging to a document."""

    document_id: uuid.UUID
    items: list[DocumentChunkResponse]
    pagination: PaginationMeta


class DocumentUploadItem(BaseModel):
    """Metadata returned for an accepted PDF upload."""

    document_id: uuid.UUID
    filename: str
    original_filename: str
    file_hash: str
    file_size: int
    processing_status: ProcessingStatus


class DuplicateUploadItem(BaseModel):
    """Details returned when an uploaded PDF matches an existing SHA-256 hash."""

    original_filename: str
    file_hash: str
    existing_document_id: uuid.UUID
    existing_title: str | None = None
    message: str


class UploadErrorItem(BaseModel):
    """Details returned when an individual file in a batch upload fails validation."""

    original_filename: str
    code: str
    message: str


class DocumentUploadResponse(BaseModel):
    """Batch upload response supporting partial failures and duplicate reporting."""

    uploaded: list[DocumentUploadItem] = Field(default_factory=list)
    duplicates: list[DuplicateUploadItem] = Field(default_factory=list)
    errors: list[UploadErrorItem] = Field(default_factory=list)
    total_received: int
    total_accepted: int
    total_rejected: int


class DocumentReprocessRequest(BaseModel):
    """Optional chunking configuration overrides when reprocessing a document."""

    chunk_size: int | None = Field(default=None, ge=100, le=2000)
    chunk_overlap: int | None = Field(default=None, ge=0, le=500)

    @field_validator("chunk_overlap")
    @classmethod
    def validate_overlap(cls, overlap: int | None, info) -> int | None:
        chunk_size = info.data.get("chunk_size")
        if overlap is not None and chunk_size is not None and overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")
        return overlap


class DocumentDeleteResponse(BaseModel):
    """Confirmation payload after deleting a document and its cascaded chunks."""

    deleted: bool
    document_id: uuid.UUID
