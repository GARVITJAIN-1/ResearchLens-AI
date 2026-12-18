"""Independent document ingestion workflow orchestrating extraction, metadata, and chunking."""

import logging
import threading
import uuid

from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.database.session import SessionLocal, get_engine
from app.models.document import Document, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from app.rag.bm25 import invalidate_shared_bm25_cache
from app.services.chunking_service import ChunkingService
from app.services.metadata_extractor import MetadataExtractorService
from app.services.pdf_extractor import PDFExtractionError, PDFExtractorService
from app.services.storage_service import ObjectStorageProtocol, TigrisStorageService

logger = logging.getLogger(__name__)

_processing_lock = threading.Lock()
_active_document_ids: set[uuid.UUID] = set()


def is_document_currently_processing(document_id: uuid.UUID) -> bool:
    """Return True if a document is actively held by an in-process ingestion worker."""
    with _processing_lock:
        return document_id in _active_document_ids


def _acquire_processing_slot(document_id: uuid.UUID) -> bool:
    with _processing_lock:
        if document_id in _active_document_ids:
            return False
        _active_document_ids.add(document_id)
        return True


def _release_processing_slot(document_id: uuid.UUID) -> None:
    with _processing_lock:
        _active_document_ids.discard(document_id)


def process_document(
    document_id: uuid.UUID,
    *,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    max_pages: int | None = None,
    settings: Settings | None = None,
    bind_engine: Engine | None = None,
    session_factory: sessionmaker[Session] | None = None,
    storage: ObjectStorageProtocol | None = None,
) -> ProcessingStatus | None:
    """Download PDF from Tigris, extract pages/metadata, chunk, and persist to PostgreSQL."""
    if not _acquire_processing_slot(document_id):
        logger.warning(
            "Skipping duplicate concurrent processing attempt",
            extra={"extra_fields": {"document_id": str(document_id)}},
        )
        return None

    cfg = settings or get_settings()
    resolved_chunk_size = chunk_size if chunk_size is not None else cfg.DEFAULT_CHUNK_SIZE
    resolved_overlap = chunk_overlap if chunk_overlap is not None else cfg.DEFAULT_CHUNK_OVERLAP
    resolved_max_pages = max_pages if max_pages is not None else cfg.MAX_PDF_PAGES
    storage_service = storage or TigrisStorageService(cfg)

    if session_factory is not None:
        factory = session_factory
    elif bind_engine is not None:
        factory = sessionmaker(bind=bind_engine, autocommit=False, autoflush=False, expire_on_commit=False)
    else:
        get_engine(cfg)
        factory = SessionLocal

    extractor = PDFExtractorService()
    metadata_extractor = MetadataExtractorService()
    chunker = ChunkingService()

    db = factory()
    try:
        doc = db.get(Document, document_id)
        if doc is None:
            logger.warning(
                "Document missing before background processing started",
                extra={"extra_fields": {"document_id": str(document_id)}},
            )
            return None

        if doc.processing_status == ProcessingStatus.PROCESSING:
            logger.warning(
                "Document already marked PROCESSING in database",
                extra={"extra_fields": {"document_id": str(document_id)}},
            )
            return None

        previous_status = doc.processing_status
        doc.processing_status = ProcessingStatus.PROCESSING
        doc.processing_error = None
        db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id))
        doc.total_chunks = 0
        db.commit()
        if previous_status == ProcessingStatus.COMPLETED:
            invalidate_shared_bm25_cache()

        with storage_service.download_to_ephemeral_file(doc.storage_path) as ephemeral_pdf:
            extraction = extractor.extract(ephemeral_pdf, max_pages=resolved_max_pages)

        if extraction.requires_ocr:
            doc.total_pages = extraction.total_pages
            doc.total_chunks = 0
            doc.processing_status = ProcessingStatus.NEEDS_OCR
            doc.processing_error = extraction.ocr_reason
            doc.metadata_json = {
                **(doc.metadata_json or {}),
                "pdf_metadata": extraction.pdf_metadata,
                "extraction_warnings": extraction.warnings,
                "requires_ocr": True,
            }
            db.commit()
            logger.info(
                "Document flagged as NEEDS_OCR",
                extra={
                    "extra_fields": {
                        "document_id": str(doc.id),
                        "total_pages": extraction.total_pages,
                    }
                },
            )
            return ProcessingStatus.NEEDS_OCR

        paper_meta = metadata_extractor.extract(extraction)
        chunk_config = chunker.build_config(
            chunk_size=resolved_chunk_size,
            chunk_overlap=resolved_overlap,
        )
        generated_chunks = chunker.chunk_pages(
            document_id=doc.id,
            pages=extraction.pages,
            config=chunk_config,
        )

        chunk_models = [
            DocumentChunk(
                document_id=doc.id,
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                section_name=chunk.section_name,
                content=chunk.content,
                character_count=chunk.character_count,
                token_count=chunk.token_count,
                chunk_metadata=chunk.metadata,
            )
            for chunk in generated_chunks
        ]

        doc.title = paper_meta.title
        doc.authors = paper_meta.authors
        doc.publication_year = paper_meta.publication_year
        doc.abstract = paper_meta.abstract
        doc.total_pages = extraction.total_pages
        doc.total_chunks = len(chunk_models)
        doc.processing_status = ProcessingStatus.COMPLETED
        doc.processing_error = None
        doc.metadata_json = {
            **(doc.metadata_json or {}),
            "pdf_metadata": extraction.pdf_metadata,
            "extraction_warnings": extraction.warnings,
            "metadata_provenance": {
                key: val.model_dump() for key, val in paper_meta.provenance.items()
            },
            "chunking_config": chunk_config.model_dump(),
            "non_empty_pages": extraction.non_empty_pages,
            "total_characters": extraction.total_characters,
        }

        if chunk_models:
            db.add_all(chunk_models)
        db.commit()
        invalidate_shared_bm25_cache()

        logger.info(
            "Document ingestion completed",
            extra={
                "extra_fields": {
                    "document_id": str(doc.id),
                    "total_pages": doc.total_pages,
                    "total_chunks": doc.total_chunks,
                    "chunk_size": chunk_config.chunk_size,
                    "chunk_overlap": chunk_config.chunk_overlap,
                }
            },
        )
        return ProcessingStatus.COMPLETED

    except (PDFExtractionError, AppError) as exc:
        db.rollback()
        err_msg = exc.message
        _mark_document_failed(db, document_id, err_msg)
        logger.warning(
            "Document ingestion failed",
            extra={
                "extra_fields": {
                    "document_id": str(document_id),
                    "code": exc.code,
                    "error": err_msg,
                }
            },
        )
        return ProcessingStatus.FAILED
    except Exception as exc:
        db.rollback()
        _mark_document_failed(db, document_id, f"Unexpected ingestion error: {exc}")
        logger.exception(
            "Unexpected failure during document ingestion",
            extra={"extra_fields": {"document_id": str(document_id)}},
            exc_info=exc,
        )
        return ProcessingStatus.FAILED
    finally:
        db.close()
        _release_processing_slot(document_id)


def _mark_document_failed(db: Session, document_id: uuid.UUID, error_message: str) -> None:
    """Persist FAILED status and error reason safely in a clean transaction."""
    try:
        doc = db.get(Document, document_id)
        if doc is not None:
            doc.processing_status = ProcessingStatus.FAILED
            doc.processing_error = error_message[:2000]
            db.commit()
    except Exception:
        db.rollback()
