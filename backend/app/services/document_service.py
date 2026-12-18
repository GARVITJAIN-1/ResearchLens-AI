"""Document management service backed by Neon PostgreSQL, Tigris, and Qdrant Cloud."""

import logging
import uuid

from fastapi import BackgroundTasks, UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    ResourceNotFoundError,
)
from app.models.document import Document, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from app.rag.bm25 import invalidate_shared_bm25_cache
from app.rag.vector_store import QdrantVectorStore
from app.schemas.common import PaginationMeta
from app.schemas.document import (
    DocumentChunkListResponse,
    DocumentChunkResponse,
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadItem,
    DocumentUploadResponse,
    DuplicateUploadItem,
    UploadErrorItem,
)
from app.services.chunking_service import ChunkingService
from app.services.ingestion_service import (
    is_document_currently_processing,
    process_document,
)
from app.services.storage_service import ObjectStorageProtocol, TigrisStorageService
from app.utils.files import (
    sanitize_filename,
    stream_and_validate_pdf_upload,
)

logger = logging.getLogger(__name__)


def _resolve_chunk_params(
    settings: Settings,
    chunk_size: int | None,
    chunk_overlap: int | None,
) -> tuple[int, int]:
    size = chunk_size if chunk_size is not None else settings.DEFAULT_CHUNK_SIZE
    overlap = chunk_overlap if chunk_overlap is not None else settings.DEFAULT_CHUNK_OVERLAP
    try:
        ChunkingService().build_config(chunk_size=size, chunk_overlap=overlap)
    except ValueError as exc:
        raise BadRequestError(str(exc), code="INVALID_CHUNKING_CONFIG") from exc
    return size, overlap


async def upload_documents(
    *,
    db: Session,
    files: list[UploadFile],
    settings: Settings,
    background_tasks: BackgroundTasks,
    storage: ObjectStorageProtocol | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> DocumentUploadResponse:
    """Validate, deduplicate, upload to Tigris, persist in PostgreSQL, and schedule ingestion."""
    if not files:
        raise BadRequestError("At least one PDF file must be provided.", code="NO_FILES_PROVIDED")

    if len(files) > settings.MAX_FILES_PER_UPLOAD:
        raise BadRequestError(
            f"Too many files in a single upload (max {settings.MAX_FILES_PER_UPLOAD}).",
            code="TOO_MANY_FILES",
            details={"max_files": settings.MAX_FILES_PER_UPLOAD, "received": len(files)},
        )

    resolved_size, resolved_overlap = _resolve_chunk_params(settings, chunk_size, chunk_overlap)
    storage_service = storage or TigrisStorageService(settings)

    uploaded_items: list[DocumentUploadItem] = []
    duplicate_items: list[DuplicateUploadItem] = []
    error_items: list[UploadErrorItem] = []
    first_fatal_error: AppError | None = None
    seen_hashes_in_batch: dict[str, Document] = {}

    for upload_file in files:
        display_name = sanitize_filename(upload_file.filename)
        validated = None
        try:
            validated = await stream_and_validate_pdf_upload(
                upload_file,
                max_size_bytes=settings.max_upload_size_bytes,
            )

            existing = seen_hashes_in_batch.get(validated.file_hash)
            if existing is None:
                existing = db.scalar(
                    select(Document).where(Document.file_hash == validated.file_hash)
                )

            if existing is not None:
                duplicate_items.append(
                    DuplicateUploadItem(
                        original_filename=validated.original_filename,
                        file_hash=validated.file_hash,
                        existing_document_id=existing.id,
                        existing_title=existing.title,
                        message=f"Duplicate of existing document '{existing.original_filename}'.",
                    )
                )
                continue

            object_key = storage_service.build_object_key(validated.stored_filename)
            storage_service.upload_pdf(
                object_key=object_key,
                file_obj=validated.file_obj,
                original_filename=validated.original_filename,
                file_hash=validated.file_hash,
                size_bytes=validated.file_size,
                content_type=validated.mime_type,
            )
        except AppError as exc:
            if first_fatal_error is None:
                first_fatal_error = exc
            error_items.append(
                UploadErrorItem(
                    original_filename=display_name,
                    code=exc.code,
                    message=exc.message,
                )
            )
            continue
        finally:
            if validated is not None:
                validated.close()
            await upload_file.close()

        doc = Document(
            filename=validated.stored_filename,
            original_filename=validated.original_filename,
            file_hash=validated.file_hash,
            file_size=validated.file_size,
            mime_type=validated.mime_type,
            processing_status=ProcessingStatus.UPLOADED,
            storage_path=object_key,
            metadata_json={
                "storage_backend": "tigris",
                "storage_bucket": storage_service.bucket_name,
                "requested_chunking_config": {
                    "chunk_size": resolved_size,
                    "chunk_overlap": resolved_overlap,
                },
            },
        )
        try:
            db.add(doc)
            db.commit()
            db.refresh(doc)
        except Exception as exc:
            db.rollback()
            try:
                storage_service.delete_pdf(object_key)
            except AppError:
                logger.warning(
                    "Failed cleaning up Tigris object after DB persistence error",
                    extra={"extra_fields": {"object_key": object_key}},
                )
            logger.exception(
                "Database error saving uploaded document metadata; cleaned up Tigris object",
                extra={"extra_fields": {"filename": validated.original_filename}},
                exc_info=exc,
            )
            error_items.append(
                UploadErrorItem(
                    original_filename=validated.original_filename,
                    code="DATABASE_PERSISTENCE_ERROR",
                    message="Failed to persist document record.",
                )
            )
            continue

        seen_hashes_in_batch[validated.file_hash] = doc
        background_tasks.add_task(
            process_document,
            doc.id,
            chunk_size=resolved_size,
            chunk_overlap=resolved_overlap,
            max_pages=settings.MAX_PDF_PAGES,
            settings=settings,
            bind_engine=db.get_bind(),
            storage=storage_service,
        )
        uploaded_items.append(
            DocumentUploadItem(
                document_id=doc.id,
                filename=doc.filename,
                original_filename=doc.original_filename,
                file_hash=doc.file_hash,
                file_size=doc.file_size,
                processing_status=doc.processing_status,
            )
        )

    if not uploaded_items:
        if duplicate_items and not error_items:
            first_dup = duplicate_items[0]
            raise ConflictError(
                first_dup.message,
                code="DUPLICATE_DOCUMENT",
                details={"duplicates": [d.model_dump(mode="json") for d in duplicate_items]},
            )
        if len(files) == 1 and first_fatal_error is not None:
            raise first_fatal_error
        raise BadRequestError(
            "All uploaded files were rejected.",
            code="UPLOAD_REJECTED",
            details={
                "duplicates": [d.model_dump(mode="json") for d in duplicate_items],
                "errors": [e.model_dump(mode="json") for e in error_items],
            },
        )

    return DocumentUploadResponse(
        uploaded=uploaded_items,
        duplicates=duplicate_items,
        errors=error_items,
        total_received=len(files),
        total_accepted=len(uploaded_items),
        total_rejected=len(duplicate_items) + len(error_items),
    )


def list_documents(
    *,
    db: Session,
    limit: int = 20,
    offset: int = 0,
    status_filter: ProcessingStatus | None = None,
    search: str | None = None,
) -> DocumentListResponse:
    """List documents with optional status filtering, keyword search, and pagination."""
    filters = []
    if status_filter is not None:
        filters.append(Document.processing_status == status_filter)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Document.title.ilike(pattern),
                Document.original_filename.ilike(pattern),
                Document.abstract.ilike(pattern),
            )
        )

    count_stmt = select(func.count()).select_from(Document)
    items_stmt = select(Document).order_by(Document.created_at.desc()).offset(offset).limit(limit)
    for condition in filters:
        count_stmt = count_stmt.where(condition)
        items_stmt = items_stmt.where(condition)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(db.scalars(items_stmt).all())

    return DocumentListResponse(
        items=[DocumentResponse.model_validate(row) for row in rows],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def get_document_by_id(*, db: Session, document_id: uuid.UUID) -> DocumentResponse:
    """Fetch a single document by UUID or raise ResourceNotFoundError."""
    doc = db.get(Document, document_id)
    if doc is None:
        raise ResourceNotFoundError(
            f"Document '{document_id}' not found.",
            details={"document_id": str(document_id)},
        )
    return DocumentResponse.model_validate(doc)


def list_document_chunks(
    *,
    db: Session,
    document_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
    page_number: int | None = None,
) -> DocumentChunkListResponse:
    """Fetch ordered chunks for a document with optional 1-based page filtering."""
    doc = db.get(Document, document_id)
    if doc is None:
        raise ResourceNotFoundError(
            f"Document '{document_id}' not found.",
            details={"document_id": str(document_id)},
        )

    count_stmt = (
        select(func.count())
        .select_from(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
    )
    items_stmt = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index.asc())
        .offset(offset)
        .limit(limit)
    )
    if page_number is not None:
        count_stmt = count_stmt.where(DocumentChunk.page_number == page_number)
        items_stmt = items_stmt.where(DocumentChunk.page_number == page_number)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(db.scalars(items_stmt).all())

    return DocumentChunkListResponse(
        document_id=document_id,
        items=[DocumentChunkResponse.model_validate(row) for row in rows],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def delete_document_by_id(
    *,
    db: Session,
    document_id: uuid.UUID,
    vector_store: QdrantVectorStore | None = None,
    storage: ObjectStorageProtocol | None = None,
    settings: Settings | None = None,
) -> DocumentDeleteResponse:
    """Delete Qdrant vectors, Tigris PDF object, and PostgreSQL document/chunks."""
    doc = db.get(Document, document_id)
    if doc is None:
        raise ResourceNotFoundError(
            f"Document '{document_id}' not found.",
            details={"document_id": str(document_id)},
        )

    if doc.processing_status == ProcessingStatus.PROCESSING or is_document_currently_processing(
        document_id
    ):
        raise ConflictError(
            "Cannot delete a document while it is actively processing.",
            code="DOCUMENT_PROCESSING_ACTIVE",
            details={"document_id": str(document_id)},
        )

    object_key = doc.storage_path
    embedding_collection = doc.embedding_collection

    if embedding_collection:
        store = vector_store or QdrantVectorStore(settings)
        store.delete_document_vectors(
            collection_name=embedding_collection,
            document_id=document_id,
        )

    storage_service = storage or TigrisStorageService(settings)
    storage_service.delete_pdf(object_key)

    db.delete(doc)
    db.commit()
    invalidate_shared_bm25_cache()

    logger.info(
        "Document deleted from Qdrant, Tigris, and PostgreSQL",
        extra={"extra_fields": {"document_id": str(document_id), "object_key": object_key}},
    )
    return DocumentDeleteResponse(deleted=True, document_id=document_id)


def reprocess_document_by_id(
    *,
    db: Session,
    document_id: uuid.UUID,
    settings: Settings,
    background_tasks: BackgroundTasks,
    storage: ObjectStorageProtocol | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> DocumentResponse:
    """Schedule reprocessing by downloading the source PDF from Tigris."""
    doc = db.get(Document, document_id)
    if doc is None:
        raise ResourceNotFoundError(
            f"Document '{document_id}' not found.",
            details={"document_id": str(document_id)},
        )

    if doc.processing_status == ProcessingStatus.PROCESSING or is_document_currently_processing(
        document_id
    ):
        raise ConflictError(
            "Document is already being processed.",
            code="DOCUMENT_ALREADY_PROCESSING",
            details={"document_id": str(document_id)},
        )

    storage_service = storage or TigrisStorageService(settings)
    if not storage_service.object_exists(doc.storage_path):
        raise ResourceNotFoundError(
            "Stored PDF object is missing in Tigris and cannot be reprocessed.",
            details={"document_id": str(document_id)},
        )

    resolved_size, resolved_overlap = _resolve_chunk_params(settings, chunk_size, chunk_overlap)
    doc.processing_status = ProcessingStatus.UPLOADED
    doc.processing_error = None
    doc.metadata_json = {
        **(doc.metadata_json or {}),
        "requested_chunking_config": {
            "chunk_size": resolved_size,
            "chunk_overlap": resolved_overlap,
        },
    }
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(
        process_document,
        doc.id,
        chunk_size=resolved_size,
        chunk_overlap=resolved_overlap,
        max_pages=settings.MAX_PDF_PAGES,
        settings=settings,
        bind_engine=db.get_bind(),
        storage=storage_service,
    )
    return DocumentResponse.model_validate(doc)
