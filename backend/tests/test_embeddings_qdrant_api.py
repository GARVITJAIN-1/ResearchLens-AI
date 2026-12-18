"""Integration tests for Qdrant vector operations, embedding workflow, and API endpoints."""

from collections.abc import Generator, Sequence
from pathlib import Path
import uuid

from fastapi.testclient import TestClient
import numpy as np
import pytest
from qdrant_client import QdrantClient, models
from sqlalchemy.orm import sessionmaker

from app.api.routes.documents import get_object_storage
from app.api.routes.embeddings import get_embedding_service, get_vector_store
from app.core.config import Settings
from app.core.exceptions import AppError
from app.database.base import Base
from app.database.session import build_engine, get_db, reset_engine
from app.main import create_app
from app.models.document import Document, EmbeddingStatus
from app.models.embedding_experiment import EmbeddingExperiment
from app.rag.embeddings import EmbeddingService
from app.rag.models_registry import (
    EmbeddingModelSpec,
    get_embedding_model_spec,
    list_embedding_models,
    preprocess_texts,
)
from app.rag.vector_store import QdrantVectorStore
from tests.pdf_fixtures import build_research_paper_pdf
from tests.test_documents_api import _InMemoryObjectStorage


class _DeterministicMockProvider:
    """Fast deterministic embedding provider producing unit-norm vectors of exact model dim."""

    def __init__(self, spec: EmbeddingModelSpec, *, should_fail: bool = False) -> None:
        self._spec = spec
        self._should_fail = should_fail

    @property
    def spec(self) -> EmbeddingModelSpec:
        return self._spec

    @property
    def device(self) -> str:
        return "cpu"

    def _encode_text(self, text: str) -> list[float]:
        vec = np.zeros(self._spec.dimension, dtype=np.float32)
        for idx, ch in enumerate(text.encode("utf-8")):
            vec[(idx + ch) % self._spec.dimension] += 1.0
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def embed_passages(
        self, texts: Sequence[str], *, batch_size: int = 32
    ) -> list[list[float]]:
        if self._should_fail:
            raise AppError(
                "Simulated embedding provider failure",
                code="EMBEDDING_MODEL_LOAD_ERROR",
                status_code=503,
            )
        processed = preprocess_texts(list(texts), self._spec, mode="passage")
        return [self._encode_text(t) for t in processed]

    def embed_query(self, query: str) -> list[float]:
        if self._should_fail:
            raise AppError(
                "Simulated embedding provider failure",
                code="EMBEDDING_MODEL_LOAD_ERROR",
                status_code=503,
            )
        processed = preprocess_texts([query], self._spec, mode="query")
        return self._encode_text(processed[0])


@pytest.fixture
def qdrant_integration_env(
    tmp_path: Path,
) -> Generator[tuple[TestClient, QdrantVectorStore, EmbeddingService, object], None, None]:
    """Isolated FastAPI TestClient wired to SQLite + real in-memory Qdrant + mock embedders."""
    reset_engine()
    db_file = tmp_path / "phase3_integration.db"
    upload_dir = tmp_path / "uploads"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"

    settings = Settings(
        _env_file=None,
        APP_NAME="ResearchLens Phase 3 Test",
        APP_ENV="test",
        LOG_LEVEL="WARNING",
        DATABASE_URL=db_url,
        QDRANT_COLLECTION_PREFIX="test_rl",
        DEFAULT_EMBEDDING_MODEL="gemini-embedding-001",
        EMBEDDING_MODEL="gemini-embedding-001",
        EMBEDDING_DIMENSION=384,
        CORS_ORIGINS=["http://localhost:3000"],
    )

    engine = build_engine(db_url)
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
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

    qdrant_client = QdrantClient(":memory:")
    vector_store = QdrantVectorStore(settings, client=qdrant_client)
    embedding_service = EmbeddingService(settings)
    for spec in list_embedding_models(include_legacy=True):
        embedding_service.register_provider(
            spec.model_name, _DeterministicMockProvider(spec)
        )

    mock_storage = _InMemoryObjectStorage()
    app = create_app(settings_override=settings)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_object_storage] = lambda: mock_storage
    app.dependency_overrides[get_vector_store] = lambda: vector_store
    app.dependency_overrides[get_embedding_service] = lambda: embedding_service

    with TestClient(app) as client:
        yield client, vector_store, embedding_service, TestingSession

    qdrant_client.close()
    engine.dispose()
    reset_engine()


def _upload_sample_document(client: TestClient) -> str:
    resp = client.post(
        "/api/documents/upload?chunk_size=300&chunk_overlap=50",
        files=[("files", ("sample_paper.pdf", build_research_paper_pdf(), "application/pdf"))],
    )
    assert resp.status_code == 201
    return resp.json()["uploaded"][0]["document_id"]


def test_embedding_models_and_collections_endpoints(
    qdrant_integration_env: tuple[TestClient, QdrantVectorStore, EmbeddingService, object],
) -> None:
    """GET /api/embeddings/models, /status, and /collections return consistent registry metadata."""
    client, _, _, _ = qdrant_integration_env

    models_resp = client.get("/api/embeddings/models")
    assert models_resp.status_code == 200
    models_data = models_resp.json()
    assert models_data["default_model"] == "gemini-embedding-001"
    assert len(models_data["models"]) == 1
    assert models_data["models"][0]["collection_name"] == "test_rl_gemini_embedding_001_384"

    cols_resp = client.get("/api/embeddings/collections")
    assert cols_resp.status_code == 200
    cols_data = cols_resp.json()
    assert cols_data["qdrant_connected"] is True
    assert len(cols_data["collections"]) == 1
    assert all(c["status"] == "not_created" for c in cols_data["collections"])


def test_generate_retrieve_duplicate_and_delete_vectors_in_qdrant(
    qdrant_integration_env: tuple[TestClient, QdrantVectorStore, EmbeddingService, object],
) -> None:
    """Generate creates collection & vectors, avoids duplicates on re-run, retrieves, and deletes."""
    client, vector_store, embedding_service, _ = qdrant_integration_env
    doc_id = _upload_sample_document(client)

    gen_resp = client.post(
        f"/api/embeddings/documents/{doc_id}/generate",
        json={"model_name": "sentence-transformers/all-MiniLM-L6-v2"},
    )
    assert gen_resp.status_code == 200
    payload = gen_resp.json()
    doc_status = payload["document"]
    exp = payload["experiment"]

    assert doc_status["embedding_status"] == "COMPLETED"
    assert doc_status["embedding_model"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert doc_status["embedding_collection"] == "test_rl_all_minilm_l6_v2"
    assert doc_status["embedded_chunks_count"] == doc_status["total_chunks"]
    assert doc_status["qdrant_vector_count"] == doc_status["total_chunks"]

    assert exp["embedding_model"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert exp["num_chunks"] == doc_status["total_chunks"]
    assert exp["total_vector_count"] == doc_status["total_chunks"]
    assert exp["status"] == "COMPLETED"

    # Duplicate insertion via repeated generate keeps exact same vector count (deterministic IDs)
    dup_resp = client.post(
        f"/api/embeddings/documents/{doc_id}/generate",
        json={"model_name": "sentence-transformers/all-MiniLM-L6-v2"},
    )
    assert dup_resp.status_code == 200
    assert dup_resp.json()["document"]["qdrant_vector_count"] == doc_status["total_chunks"]

    # Vector retrieval check against Qdrant
    spec = get_embedding_model_spec("sentence-transformers/all-MiniLM-L6-v2")
    q_vec = embedding_service.get_provider(spec.model_name).embed_query(
        "BETA_PAGE_TWO methodology chunk sizes"
    )
    hits = vector_store.search_vectors(spec=spec, query_vector=q_vec, limit=3)
    assert len(hits) >= 1
    assert hits[0].document_id == doc_id
    assert hits[0].embedding_model == spec.model_name
    assert hits[0].page_number in {1, 2, 3}

    # Verify status endpoint
    status_resp = client.get(f"/api/embeddings/documents/{doc_id}/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["qdrant_vector_count"] == doc_status["total_chunks"]

    # Vector deletion removes all points for document
    vector_store.delete_document_vectors(
        collection_name="test_rl_all_minilm_l6_v2",
        document_id=doc_id,
    )
    assert (
        vector_store.count_document_vectors(
            collection_name="test_rl_all_minilm_l6_v2",
            document_id=doc_id,
        )
        == 0
    )


def test_dimension_mismatch_in_existing_qdrant_collection_raises_409(
    qdrant_integration_env: tuple[TestClient, QdrantVectorStore, EmbeddingService, object],
) -> None:
    """If an existing Qdrant collection has the wrong vector size, API rejects with 409."""
    client, vector_store, _, _ = qdrant_integration_env
    doc_id = _upload_sample_document(client)

    raw_client = vector_store._get_client()
    raw_client.create_collection(
        collection_name="test_rl_bge_base_en_v1_5",
        vectors_config=models.VectorParams(size=128, distance=models.Distance.COSINE),
    )

    resp = client.post(
        f"/api/embeddings/documents/{doc_id}/generate",
        json={"model_name": "BAAI/bge-base-en-v1.5"},
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "COLLECTION_DIMENSION_MISMATCH"


def test_rebuild_with_different_model_and_failure_preserves_existing_vectors(
    qdrant_integration_env: tuple[TestClient, QdrantVectorStore, EmbeddingService, object],
) -> None:
    """Rebuild switches collections cleanly and preserves prior vectors when failure occurs."""
    client, vector_store, embedding_service, TestingSession = qdrant_integration_env
    doc_id = _upload_sample_document(client)

    # 1. Embed with MiniLM (384d)
    first = client.post(
        f"/api/embeddings/documents/{doc_id}/generate",
        json={"model_name": "sentence-transformers/all-MiniLM-L6-v2"},
    )
    assert first.status_code == 200
    chunk_count = first.json()["document"]["total_chunks"]

    # 2. Rebuild with BGE (768d) -> moves vectors to BGE collection, removes old MiniLM vectors
    rebuild_ok = client.post(
        f"/api/embeddings/documents/{doc_id}/rebuild",
        json={"model_name": "BAAI/bge-base-en-v1.5"},
    )
    assert rebuild_ok.status_code == 200
    assert rebuild_ok.json()["document"]["embedding_model"] == "BAAI/bge-base-en-v1.5"
    assert rebuild_ok.json()["document"]["embedding_collection"] == "test_rl_bge_base_en_v1_5"
    assert (
        vector_store.count_document_vectors(
            collection_name="test_rl_all_minilm_l6_v2",
            document_id=doc_id,
        )
        == 0
    )
    assert (
        vector_store.count_document_vectors(
            collection_name="test_rl_bge_base_en_v1_5",
            document_id=doc_id,
        )
        == chunk_count
    )

    # 3. Inject failing E5 provider and attempt rebuild -> existing BGE vectors must stay intact!
    e5_spec = get_embedding_model_spec("intfloat/e5-base-v2")
    embedding_service.register_provider(
        e5_spec.model_name, _DeterministicMockProvider(e5_spec, should_fail=True)
    )

    rebuild_fail = client.post(
        f"/api/embeddings/documents/{doc_id}/rebuild",
        json={"model_name": "intfloat/e5-base-v2"},
    )
    assert rebuild_fail.status_code == 503
    assert rebuild_fail.json()["error"]["code"] == "EMBEDDING_MODEL_LOAD_ERROR"

    # Existing BGE vectors and COMPLETED metadata are preserved
    assert (
        vector_store.count_document_vectors(
            collection_name="test_rl_bge_base_en_v1_5",
            document_id=doc_id,
        )
        == chunk_count
    )
    with TestingSession() as session:
        doc_row = session.get(Document, uuid.UUID(doc_id))
        assert doc_row is not None
        assert doc_row.embedding_status == EmbeddingStatus.COMPLETED
        assert doc_row.embedding_model == "BAAI/bge-base-en-v1.5"
        assert doc_row.embedding_collection == "test_rl_bge_base_en_v1_5"
        assert doc_row.embedding_error is not None
        assert session.query(EmbeddingExperiment).filter_by(status="FAILED").count() == 1


def test_unavailable_qdrant_handled_gracefully_by_status_and_collections(
    qdrant_integration_env: tuple[TestClient, QdrantVectorStore, EmbeddingService, object],
) -> None:
    """Status and collections endpoints degrade gracefully when Qdrant is unreachable."""
    client, _, _, _ = qdrant_integration_env
    unreachable_store = QdrantVectorStore(
        Settings(
            _env_file=None,
            QDRANT_URL="http://127.0.0.1:59998",
            QDRANT_TIMEOUT_SECONDS=0.5,
        )
    )
    client.app.dependency_overrides[get_vector_store] = lambda: unreachable_store

    status_resp = client.get("/api/embeddings/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["qdrant_connected"] is False
    assert status_resp.json()["qdrant_error"] is not None

    cols_resp = client.get("/api/embeddings/collections")
    assert cols_resp.status_code == 200
    assert cols_resp.json()["qdrant_connected"] is False
    assert cols_resp.json()["collections"] == []
