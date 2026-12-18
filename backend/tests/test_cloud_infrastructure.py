"""Unit and opt-in live integration tests for Neon, Tigris, and Qdrant Cloud."""

import io
import os
from pathlib import Path
import uuid

from botocore.exceptions import ClientError
from fastapi.testclient import TestClient
import pytest

from app.api.routes.documents import get_object_storage
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, DatabaseConnectionError, ResourceNotFoundError
from app.database.base import Base
from app.database.session import build_engine, get_db, get_engine, reset_engine
from app.main import create_app
from app.models.embedding_experiment import EmbeddingExperiment
from app.rag.models_registry import get_embedding_model_spec
from app.rag.vector_store import QdrantVectorStore, build_vector_payload, generate_point_id
from app.services.storage_service import TigrisStorageService
from tests.pdf_fixtures import build_research_paper_pdf
from tests.test_documents_api import _InMemoryObjectStorage


class _FakeS3Client:
    """Mock boto3 S3 client verifying Tigris upload, download, head, presign, and delete."""

    def __init__(self, *, fail_on: str | None = None) -> None:
        self.objects: dict[str, bytes] = {}
        self.extra_args: dict[str, dict] = {}
        self.fail_on = fail_on

    def _maybe_fail(self, op: str) -> None:
        if self.fail_on == op:
            raise ClientError(
                {"Error": {"Code": "ServiceUnavailable", "Message": "Outage"}, "ResponseMetadata": {"HTTPStatusCode": 503}},
                op,
            )

    def upload_fileobj(self, file_obj, bucket: str, key: str, ExtraArgs=None) -> None:
        self._maybe_fail("upload_fileobj")
        self.objects[f"{bucket}/{key}"] = file_obj.read()
        self.extra_args[f"{bucket}/{key}"] = dict(ExtraArgs or {})

    def head_object(self, Bucket: str, Key: str) -> dict:
        self._maybe_fail("head_object")
        full = f"{Bucket}/{Key}"
        if full not in self.objects:
            raise ClientError(
                {"Error": {"Code": "404", "Message": "Not Found"}, "ResponseMetadata": {"HTTPStatusCode": 404}},
                "HeadObject",
            )
        return {"ETag": '"etag-123"', "ContentLength": len(self.objects[full])}

    def get_object(self, Bucket: str, Key: str) -> dict:
        self._maybe_fail("get_object")
        full = f"{Bucket}/{Key}"
        if full not in self.objects:
            raise ClientError(
                {"Error": {"Code": "NoSuchKey", "Message": "Not Found"}, "ResponseMetadata": {"HTTPStatusCode": 404}},
                "GetObject",
            )
        return {"Body": io.BytesIO(self.objects[full])}

    def download_fileobj(self, Bucket: str, Key: str, file_obj) -> None:
        self._maybe_fail("download_fileobj")
        full = f"{Bucket}/{Key}"
        if full not in self.objects:
            raise ClientError(
                {"Error": {"Code": "404", "Message": "Not Found"}, "ResponseMetadata": {"HTTPStatusCode": 404}},
                "GetObject",
            )
        file_obj.write(self.objects[full])

    def delete_object(self, Bucket: str, Key: str) -> None:
        self._maybe_fail("delete_object")
        self.objects.pop(f"{Bucket}/{Key}", None)

    def generate_presigned_url(self, ClientMethod: str, Params: dict, ExpiresIn: int) -> str:
        self._maybe_fail("generate_presigned_url")
        return f"https://fly.storage.tigris.dev/{Params['Bucket']}/{Params['Key']}?X-Amz-Expires={ExpiresIn}"

    def head_bucket(self, Bucket: str) -> dict:
        self._maybe_fail("head_bucket")
        return {}


def test_missing_cloud_credentials_fail_explicitly_without_local_fallback() -> None:
    """Missing Neon, Qdrant Cloud, or Tigris config raises explicit 503 errors."""
    reset_engine()
    empty_settings = Settings(_env_file=None)

    with pytest.raises(DatabaseConnectionError, match="DATABASE_URL is not configured"):
        get_engine(empty_settings)

    qdrant_store = QdrantVectorStore(empty_settings)
    with pytest.raises(AppError, match="Qdrant Cloud credentials"):
        qdrant_store._get_client()

    tigris = TigrisStorageService(empty_settings)
    with pytest.raises(AppError, match="Tigris object storage configuration missing"):
        tigris.object_exists("documents/missing.pdf")

    connected, err = tigris.check_health()
    assert connected is False
    assert err is not None
    reset_engine()


def test_tigris_storage_service_upload_download_delete_and_ephemeral_cleanup() -> None:
    """TigrisStorageService manages private PDF objects and deletes ephemeral temp files."""
    fake_s3 = _FakeS3Client()
    settings = Settings(
        _env_file=None,
        TIGRIS_BUCKET_NAME="researchlens-documents",
        TIGRIS_ENDPOINT_URL="https://fly.storage.tigris.dev",
        TIGRIS_ACCESS_KEY_ID="test-key",
        TIGRIS_SECRET_ACCESS_KEY="test-secret",
    )
    storage = TigrisStorageService(settings, client=fake_s3)

    pdf_bytes = build_research_paper_pdf()
    key = storage.build_object_key("paper123.pdf")
    res = storage.upload_pdf(
        object_key=key,
        file_obj=io.BytesIO(pdf_bytes),
        original_filename="paper.pdf",
        file_hash="abc" * 21 + "a",
        size_bytes=len(pdf_bytes),
    )

    assert res.object_key == "documents/paper123.pdf"
    assert res.bucket == "researchlens-documents"
    assert fake_s3.extra_args["researchlens-documents/documents/paper123.pdf"]["ContentType"] == "application/pdf"
    assert "ACL" not in fake_s3.extra_args["researchlens-documents/documents/paper123.pdf"]
    assert storage.object_exists(key) is True
    assert storage.object_exists("documents/nonexistent.pdf") is False
    assert storage.download_pdf_bytes(key) == pdf_bytes

    url = storage.generate_presigned_download_url(key, expires_in=120)
    assert "researchlens-documents/documents/paper123.pdf" in url
    assert "X-Amz-Expires=120" in url

    ephemeral_path_seen: Path | None = None
    with storage.download_to_ephemeral_file(key) as tmp_path:
        ephemeral_path_seen = tmp_path
        assert tmp_path.exists()
        assert tmp_path.read_bytes() == pdf_bytes
    assert ephemeral_path_seen is not None and not ephemeral_path_seen.exists()

    with pytest.raises(ResourceNotFoundError):
        storage.download_pdf_bytes("documents/nonexistent.pdf")

    storage.delete_pdf(key)
    assert storage.object_exists(key) is False


def test_cloud_outage_consistency_on_upload_and_delete(tmp_path: Path) -> None:
    """Cloud failures never leave orphaned Tigris objects or partially deleted DB rows."""
    reset_engine()
    db_file = tmp_path / "cloud_outage.db"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"
    settings = Settings(_env_file=None, DATABASE_URL=db_url, LOG_LEVEL="WARNING")

    engine = build_engine(db_url)
    import app.models  # noqa: F401
    from sqlalchemy.orm import sessionmaker

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    # 1. Tigris upload outage -> 503, 0 DB rows
    failing_s3 = _FakeS3Client(fail_on="upload_fileobj")
    tigris_fail = TigrisStorageService(
        Settings(
            _env_file=None,
            TIGRIS_BUCKET_NAME="researchlens-documents",
            TIGRIS_ENDPOINT_URL="https://fly.storage.tigris.dev",
            TIGRIS_ACCESS_KEY_ID="k",
            TIGRIS_SECRET_ACCESS_KEY="s",
        ),
        client=failing_s3,
    )
    app = create_app(settings_override=settings)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_object_storage] = lambda: tigris_fail

    with TestClient(app) as client:
        resp = client.post(
            "/api/documents/upload",
            files=[("files", ("outage.pdf", build_research_paper_pdf(), "application/pdf"))],
        )
        assert resp.status_code == 503
        assert resp.json()["error"]["code"] == "OBJECT_STORAGE_UPLOAD_FAILED"
        assert client.get("/api/documents").json()["items"] == []

    # 2. Successful upload followed by Tigris delete outage -> 503, DB row preserved for retry
    working_storage = _InMemoryObjectStorage()
    app.dependency_overrides[get_object_storage] = lambda: working_storage

    with TestClient(app) as client:
        up = client.post(
            "/api/documents/upload",
            files=[("files", ("retry.pdf", build_research_paper_pdf(), "application/pdf"))],
        )
        assert up.status_code == 201
        doc_id = up.json()["uploaded"][0]["document_id"]

        # Swap to storage that fails delete_object
        def fail_delete(_key: str) -> None:
            raise AppError("Tigris delete outage", code="OBJECT_STORAGE_DELETE_FAILED", status_code=503)

        working_storage.delete_pdf = fail_delete  # type: ignore[method-assign]
        del_fail = client.delete(f"/api/documents/{doc_id}")
        assert del_fail.status_code == 503
        assert client.get(f"/api/documents/{doc_id}").status_code == 200

    engine.dispose()
    reset_engine()


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_CLOUD_TESTS") != "1",
    reason="Set RUN_LIVE_CLOUD_TESTS=1 to run against live Neon, Qdrant Cloud, and Tigris.",
)
def test_live_cloud_stack_neon_tigris_qdrant_e2e() -> None:
    """Verify real Neon PostgreSQL + Tigris S3 + Qdrant Cloud end-to-end lifecycle."""
    reset_engine()
    get_settings.cache_clear()
    settings = get_settings()

    # 1. Direct Tigris health & roundtrip check
    storage = TigrisStorageService(settings)
    tigris_ok, tigris_err = storage.check_health()
    assert tigris_ok is True, f"Tigris check failed: {tigris_err}"

    # 2. Direct Qdrant Cloud health check
    vector_store = QdrantVectorStore(settings)
    qdrant_ok, qdrant_err = vector_store.check_health()
    assert qdrant_ok is True, f"Qdrant Cloud check failed: {qdrant_err}"

    # 3. Full FastAPI E2E against Neon + Tigris + Qdrant Cloud
    app = create_app()
    doc_id: str | None = None
    exp_id: str | None = None

    with TestClient(app) as client:
        health_resp = client.get("/api/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["status"] == "ok"
        assert health_resp.json()["database"]["connected"] is True

        unique_title = f"Cloud E2E Paper {uuid.uuid4().hex[:8]}"
        pdf_bytes = build_research_paper_pdf(title=unique_title)
        up_resp = client.post(
            "/api/documents/upload?chunk_size=300&chunk_overlap=50",
            files=[("files", (f"cloud_e2e_{uuid.uuid4().hex[:6]}.pdf", pdf_bytes, "application/pdf"))],
        )
        assert up_resp.status_code == 201
        doc_id = up_resp.json()["uploaded"][0]["document_id"]

        detail = client.get(f"/api/documents/{doc_id}").json()
        assert detail["processing_status"] == "COMPLETED"
        assert detail["total_chunks"] >= 3

        # Confirm object exists in Tigris
        from sqlalchemy.orm import Session
        from app.models.document import Document

        engine = get_engine(settings)
        with Session(engine) as db:
            row = db.get(Document, uuid.UUID(doc_id))
            assert row is not None
            object_key = row.storage_path
        assert storage.object_exists(object_key) is True

        # Generate embeddings into Qdrant Cloud using SentenceTransformer
        emb_resp = client.post(
            f"/api/embeddings/documents/{doc_id}/generate",
            json={"model_name": "sentence-transformers/all-MiniLM-L6-v2"},
        )
        assert emb_resp.status_code == 200
        emb_data = emb_resp.json()
        exp_id = emb_data["experiment"]["id"]
        assert emb_data["document"]["embedding_status"] == "COMPLETED"
        assert emb_data["document"]["qdrant_vector_count"] == detail["total_chunks"]

        # Delete via API -> verifies Qdrant Cloud + Tigris + Neon cleanup
        del_resp = client.delete(f"/api/documents/{doc_id}")
        assert del_resp.status_code == 200
        assert storage.object_exists(object_key) is False
        assert (
            vector_store.count_document_vectors(
                collection_name=emb_data["document"]["embedding_collection"],
                document_id=doc_id,
            )
            == 0
        )

        # Clean up temporary EmbeddingExperiment row in Neon
        with Session(engine) as db:
            exp_row = db.get(EmbeddingExperiment, uuid.UUID(exp_id))
            if exp_row is not None:
                db.delete(exp_row)
                db.commit()

    reset_engine()
