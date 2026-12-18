"""Integration tests for Phase 2/5 document upload, Tigris abstraction, ingestion, and lifecycle APIs."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
import tempfile
from typing import BinaryIO

from fastapi.testclient import TestClient
import pytest

from app.api.routes.documents import get_object_storage
from app.core.config import Settings
from app.core.exceptions import ResourceNotFoundError
from app.database.base import Base
from app.database.session import build_engine, get_db, reset_engine
from app.main import create_app
from app.models.document import Document, ProcessingStatus
from app.services.storage_service import StoredObjectResult
from tests.pdf_fixtures import (
    build_corrupted_pdf_bytes,
    build_research_paper_pdf,
    build_scanned_image_only_pdf,
)


class _InMemoryObjectStorage:
    """Deterministic in-memory mock of Tigris ObjectStorageProtocol for tests."""

    def __init__(self, bucket: str = "researchlens-documents") -> None:
        self._bucket = bucket
        self.objects: dict[str, bytes] = {}
        self.metadata: dict[str, dict[str, str]] = {}

    @property
    def bucket_name(self) -> str:
        return self._bucket

    def build_object_key(self, stored_filename: str) -> str:
        return f"documents/{stored_filename.lstrip('/')}"

    def upload_pdf(
        self,
        *,
        object_key: str,
        file_obj: BinaryIO,
        original_filename: str,
        file_hash: str,
        size_bytes: int,
        content_type: str = "application/pdf",
    ) -> StoredObjectResult:
        file_obj.seek(0)
        data = file_obj.read()
        self.objects[object_key] = data
        self.metadata[object_key] = {
            "original_filename": original_filename,
            "sha256": file_hash,
            "content_type": content_type,
        }
        return StoredObjectResult(
            object_key=object_key,
            bucket=self._bucket,
            etag="mock-etag",
            size_bytes=len(data),
        )

    def download_pdf_bytes(self, object_key: str) -> bytes:
        if object_key not in self.objects:
            raise ResourceNotFoundError(f"Missing object {object_key}")
        return self.objects[object_key]

    @contextmanager
    def download_to_ephemeral_file(self, object_key: str) -> Generator[Path, None, None]:
        data = self.download_pdf_bytes(object_key)
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp_path = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.close()
            yield tmp_path
        finally:
            tmp_path.unlink(missing_ok=True)

    def delete_pdf(self, object_key: str) -> None:
        self.objects.pop(object_key, None)
        self.metadata.pop(object_key, None)

    def object_exists(self, object_key: str) -> bool:
        return object_key in self.objects

    def generate_presigned_download_url(
        self, object_key: str, *, expires_in: int | None = None
    ) -> str:
        return f"https://mock-tigris.local/{self._bucket}/{object_key}?expires={expires_in or 300}"

    def check_health(self) -> tuple[bool, str | None]:
        return True, None


@pytest.fixture
def integration_env(
    tmp_path: Path,
) -> Generator[tuple[TestClient, _InMemoryObjectStorage, object], None, None]:
    """Create an isolated TestClient backed by a temp DB and mocked Tigris object storage."""
    reset_engine()
    db_file = tmp_path / "integration.db"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"

    settings = Settings(
        _env_file=None,
        APP_NAME="ResearchLens Integration Test",
        APP_ENV="test",
        LOG_LEVEL="WARNING",
        DATABASE_URL=db_url,
        MAX_UPLOAD_SIZE_MB=1,
        MAX_PDF_PAGES=20,
        CORS_ORIGINS=["http://localhost:3000"],
    )

    engine = build_engine(db_url)
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    from sqlalchemy.orm import sessionmaker

    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    mock_storage = _InMemoryObjectStorage()
    app = create_app(settings_override=settings)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_object_storage] = lambda: mock_storage

    with TestClient(app) as client:
        yield client, mock_storage, TestingSession

    engine.dispose()
    reset_engine()


def test_upload_valid_pdf_extracts_metadata_and_page_chunks(
    integration_env: tuple[TestClient, _InMemoryObjectStorage, object],
) -> None:
    """Uploading a valid multi-page PDF persists in Tigris, extracts metadata, and saves page chunks."""
    client, mock_storage, _ = integration_env
    pdf_bytes = build_research_paper_pdf()

    upload_resp = client.post(
        "/api/documents/upload?chunk_size=300&chunk_overlap=50",
        files=[("files", ("../evil_path/paper.pdf", pdf_bytes, "application/pdf"))],
    )

    assert upload_resp.status_code == 201
    upload_data = upload_resp.json()
    assert upload_data["total_accepted"] == 1
    assert upload_data["total_rejected"] == 0
    doc_id = upload_data["uploaded"][0]["document_id"]
    assert upload_data["uploaded"][0]["original_filename"] == "paper.pdf"

    detail_resp = client.get(f"/api/documents/{doc_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert "storage_path" not in detail
    assert detail["processing_status"] == "COMPLETED"
    assert detail["title"] == "Hybrid Retrieval Architectures for Scientific Literature"
    assert detail["authors"] == ["Ada Lovelace", "Alan Turing"]
    assert detail["publication_year"] == 2024
    assert detail["abstract"] is not None
    assert detail["total_pages"] == 3
    assert detail["total_chunks"] >= 3

    # Verify object stored in Tigris under documents/<uuid>.pdf
    assert len(mock_storage.objects) == 1
    obj_key = next(iter(mock_storage.objects.keys()))
    assert obj_key.startswith("documents/")
    assert mock_storage.metadata[obj_key]["original_filename"] == "paper.pdf"

    chunks_resp = client.get(f"/api/documents/{doc_id}/chunks")
    assert chunks_resp.status_code == 200
    chunks_payload = chunks_resp.json()
    assert chunks_payload["pagination"]["total"] == detail["total_chunks"]
    assert {c["page_number"] for c in chunks_payload["items"]} == {1, 2, 3}

    page2_resp = client.get(f"/api/documents/{doc_id}/chunks?page_number=2")
    assert page2_resp.status_code == 200
    page2_chunks = page2_resp.json()["items"]
    assert len(page2_chunks) >= 1
    assert all(c["page_number"] == 2 for c in page2_chunks)
    assert any("BETA_PAGE_TWO" in c["content"] for c in page2_chunks)


def test_upload_multiple_pdfs_with_partial_failure_and_list_search(
    integration_env: tuple[TestClient, _InMemoryObjectStorage, object],
) -> None:
    """Batch upload accepts valid PDFs, rejects invalid ones, and supports listing/search."""
    client, _, _ = integration_env
    pdf1 = build_research_paper_pdf(title="First Paper on Transformers", authors="Grace Hopper")

    resp = client.post(
        "/api/documents/upload",
        files=[
            ("files", ("first.pdf", pdf1, "application/pdf")),
            ("files", ("not_a_pdf.txt", b"hello world", "text/plain")),
        ],
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["total_received"] == 2
    assert body["total_accepted"] == 1
    assert body["total_rejected"] == 1
    assert body["errors"][0]["code"] == "INVALID_FILE_EXTENSION"

    list_resp = client.get("/api/documents?search=Transformers&status=COMPLETED")
    assert list_resp.status_code == 200
    items = list_resp.json()["items"]
    assert len(items) == 1
    assert items[0]["title"] == "First Paper on Transformers"


def test_duplicate_upload_rejected_without_storing_duplicate_object(
    integration_env: tuple[TestClient, _InMemoryObjectStorage, object],
) -> None:
    """Duplicate SHA-256 uploads return 409 Conflict and store only one Tigris object."""
    client, mock_storage, _ = integration_env
    pdf_bytes = build_research_paper_pdf()

    first = client.post(
        "/api/documents/upload",
        files=[("files", ("paper.pdf", pdf_bytes, "application/pdf"))],
    )
    assert first.status_code == 201

    second = client.post(
        "/api/documents/upload",
        files=[("files", ("paper_copy.pdf", pdf_bytes, "application/pdf"))],
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "DUPLICATE_DOCUMENT"
    assert len(mock_storage.objects) == 1


def test_empty_invalid_and_oversized_uploads_rejected(
    integration_env: tuple[TestClient, _InMemoryObjectStorage, object],
) -> None:
    """Empty files, non-PDF signatures, and oversized uploads fail cleanly without Tigris writes."""
    client, mock_storage, _ = integration_env

    empty_resp = client.post(
        "/api/documents/upload",
        files=[("files", ("empty.pdf", b"", "application/pdf"))],
    )
    assert empty_resp.status_code == 400
    assert empty_resp.json()["error"]["code"] == "EMPTY_FILE"

    bad_sig_resp = client.post(
        "/api/documents/upload",
        files=[("files", ("fake.pdf", b"not-a-pdf-header", "application/pdf"))],
    )
    assert bad_sig_resp.status_code == 400
    assert bad_sig_resp.json()["error"]["code"] == "INVALID_PDF_SIGNATURE"

    oversized_payload = b"%PDF-1.4\n" + (b"0" * (1024 * 1024 + 128))
    oversized_resp = client.post(
        "/api/documents/upload",
        files=[("files", ("huge.pdf", oversized_payload, "application/pdf"))],
    )
    assert oversized_resp.status_code == 413
    assert oversized_resp.json()["error"]["code"] == "FILE_TOO_LARGE"
    assert mock_storage.objects == {}


def test_corrupted_and_scanned_pdfs_set_failed_and_needs_ocr_states(
    integration_env: tuple[TestClient, _InMemoryObjectStorage, object],
) -> None:
    """Corrupted PDFs transition to FAILED; image-only PDFs transition to NEEDS_OCR."""
    client, _, _ = integration_env

    corrupt_resp = client.post(
        "/api/documents/upload",
        files=[("files", ("corrupt.pdf", build_corrupted_pdf_bytes(), "application/pdf"))],
    )
    assert corrupt_resp.status_code == 201
    corrupt_id = corrupt_resp.json()["uploaded"][0]["document_id"]

    corrupt_detail = client.get(f"/api/documents/{corrupt_id}").json()
    assert corrupt_detail["processing_status"] == "FAILED"
    assert corrupt_detail["processing_error"] is not None

    scanned_resp = client.post(
        "/api/documents/upload",
        files=[("files", ("scan.pdf", build_scanned_image_only_pdf(), "application/pdf"))],
    )
    assert scanned_resp.status_code == 201
    scanned_id = scanned_resp.json()["uploaded"][0]["document_id"]

    scanned_detail = client.get(f"/api/documents/{scanned_id}").json()
    assert scanned_detail["processing_status"] == "NEEDS_OCR"
    assert scanned_detail["total_chunks"] == 0


def test_reprocess_concurrent_guard_and_delete_cascade(
    integration_env: tuple[TestClient, _InMemoryObjectStorage, object],
) -> None:
    """Reprocess downloads from Tigris, blocks concurrent reprocessing, and delete cleans DB + Tigris."""
    client, mock_storage, TestingSession = integration_env
    pdf_bytes = build_research_paper_pdf(repeat_body_paragraphs=8)

    upload_resp = client.post(
        "/api/documents/upload?chunk_size=800&chunk_overlap=100",
        files=[("files", ("reproc.pdf", pdf_bytes, "application/pdf"))],
    )
    doc_id = upload_resp.json()["uploaded"][0]["document_id"]
    initial_detail = client.get(f"/api/documents/{doc_id}").json()
    assert initial_detail["processing_status"] == "COMPLETED"

    reproc_resp = client.post(
        f"/api/documents/{doc_id}/reprocess",
        json={"chunk_size": 300, "chunk_overlap": 50},
    )
    assert reproc_resp.status_code == 202

    updated_detail = client.get(f"/api/documents/{doc_id}").json()
    assert updated_detail["processing_status"] == "COMPLETED"
    assert updated_detail["metadata_json"]["chunking_config"]["chunk_size"] == 300

    # Verify presigned download URL endpoint works
    dl_url_resp = client.get(f"/api/documents/{doc_id}/download-url")
    assert dl_url_resp.status_code == 200
    assert dl_url_resp.json()["download_url"].startswith("https://")

    with TestingSession() as session:
        import uuid

        row = session.get(Document, uuid.UUID(doc_id))
        assert row is not None
        row.processing_status = ProcessingStatus.PROCESSING
        session.commit()

    conflict_resp = client.post(f"/api/documents/{doc_id}/reprocess")
    assert conflict_resp.status_code == 409
    assert conflict_resp.json()["error"]["code"] == "DOCUMENT_ALREADY_PROCESSING"

    with TestingSession() as session:
        row = session.get(Document, uuid.UUID(doc_id))
        assert row is not None
        row.processing_status = ProcessingStatus.COMPLETED
        session.commit()

    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    assert client.get(f"/api/documents/{doc_id}").status_code == 404
    assert mock_storage.objects == {}
