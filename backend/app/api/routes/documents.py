"""Document ingestion, inspection, chunk retrieval, and lifecycle API routes."""

from functools import lru_cache
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.routes.embeddings import get_vector_store
from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models.document import ProcessingStatus
from app.rag.vector_store import QdrantVectorStore
from app.schemas.document import (
    DocumentChunkListResponse,
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentReprocessRequest,
    DocumentResponse,
    DocumentUploadResponse,
)
from app.services.document_service import (
    delete_document_by_id,
    get_document_by_id,
    list_document_chunks,
    list_documents,
    reprocess_document_by_id,
    upload_documents,
)
from app.services.storage_service import ObjectStorageProtocol, TigrisStorageService

router = APIRouter(prefix="/documents", tags=["Documents"])


@lru_cache(maxsize=1)
def _cached_object_storage() -> TigrisStorageService:
    return TigrisStorageService(get_settings())


def get_object_storage(settings: Settings = Depends(get_settings)) -> ObjectStorageProtocol:
    """Provide a Tigris object storage client (overridable in tests)."""
    if settings is get_settings():
        return _cached_object_storage()
    return TigrisStorageService(settings)


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload one or more research PDFs to Tigris for ingestion",
)
async def upload_research_documents(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    chunk_size: int | None = Query(default=None, ge=100, le=2000),
    chunk_overlap: int | None = Query(default=None, ge=0, le=500),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    storage: ObjectStorageProtocol = Depends(get_object_storage),
) -> DocumentUploadResponse:
    """Validate, deduplicate, upload to Tigris, and schedule ingestion for uploaded PDFs."""
    return await upload_documents(
        db=db,
        files=files,
        settings=settings,
        background_tasks=background_tasks,
        storage=storage,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List uploaded research documents",
)
def get_documents(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: ProcessingStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=200),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """Return paginated documents with optional processing status and search filters."""
    return list_documents(
        db=db,
        limit=limit,
        offset=offset,
        status_filter=status_filter,
        search=search,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document details and extracted paper metadata",
)
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """Return metadata and processing status for a specific document."""
    return get_document_by_id(db=db, document_id=document_id)


@router.get(
    "/{document_id}/chunks",
    response_model=DocumentChunkListResponse,
    summary="Get extracted page-aware chunks for a document",
)
def get_document_chunks(
    document_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    page_number: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
) -> DocumentChunkListResponse:
    """Return ordered chunks with page-level provenance for a document."""
    return list_document_chunks(
        db=db,
        document_id=document_id,
        limit=limit,
        offset=offset,
        page_number=page_number,
    )


@router.get(
    "/{document_id}/download-url",
    summary="Generate a temporary presigned Tigris download URL",
)
def get_document_download_url(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    storage: ObjectStorageProtocol = Depends(get_object_storage),
) -> dict[str, object]:
    """Return a short-lived presigned URL for a private Tigris PDF object."""
    doc = get_document_by_id(db=db, document_id=document_id)
    from app.models.document import Document as DocumentModel

    row = db.get(DocumentModel, document_id)
    assert row is not None
    url = storage.generate_presigned_download_url(row.storage_path)
    return {
        "document_id": str(doc.id),
        "original_filename": doc.original_filename,
        "download_url": url,
        "expires_in_seconds": settings.TIGRIS_PRESIGNED_URL_TTL_SECONDS,
    }


@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
    summary="Delete a document, its Tigris object, chunks, and Qdrant vectors",
)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
    storage: ObjectStorageProtocol = Depends(get_object_storage),
) -> DocumentDeleteResponse:
    """Remove vectors from Qdrant Cloud, PDF from Tigris, and records from PostgreSQL."""
    return delete_document_by_id(
        db=db,
        document_id=document_id,
        vector_store=vector_store,
        storage=storage,
        settings=settings,
    )


@router.post(
    "/{document_id}/reprocess",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Reprocess an existing document from Tigris object storage",
)
def reprocess_document(
    document_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    payload: DocumentReprocessRequest | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    storage: ObjectStorageProtocol = Depends(get_object_storage),
) -> DocumentResponse:
    """Download source PDF from Tigris and re-run extraction, metadata, and chunking."""
    return reprocess_document_by_id(
        db=db,
        document_id=document_id,
        settings=settings,
        background_tasks=background_tasks,
        storage=storage,
        chunk_size=payload.chunk_size if payload else None,
        chunk_overlap=payload.chunk_overlap if payload else None,
    )
