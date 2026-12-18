"""Phase 6 unit & mocked workflow tests for Google Gemini cloud embeddings."""

from collections.abc import Generator
import math
from pathlib import Path
from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
import pytest
from qdrant_client import QdrantClient, models
from sqlalchemy.orm import sessionmaker

from app.api.routes.documents import get_object_storage
from app.api.routes.embeddings import get_embedding_service, get_vector_store
from app.core.config import Settings
from app.core.exceptions import AppError, BadRequestError
from app.database.base import Base
from app.database.session import build_engine, get_db, reset_engine
from app.main import create_app
from app.models.document import Document, EmbeddingStatus
from app.models.embedding_experiment import EmbeddingExperiment
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.models_registry import get_collection_name, get_embedding_model_spec
from app.rag.vector_store import QdrantVectorStore
from tests.pdf_fixtures import build_research_paper_pdf
from tests.test_documents_api import _InMemoryObjectStorage


class _MockGeminiModelsEndpoint:
    """Configurable fake google-genai client.models endpoint."""

    def __init__(self, handler) -> None:
        self._handler = handler
        self.calls: list[dict[str, object]] = []

    def embed_content(self, *, model: str, contents: list[str], config: object):
        call_index = len(self.calls)
        self.calls.append(
            {
                "model": model,
                "contents": list(contents),
                "task_type": getattr(config, "task_type", None),
                "output_dimensionality": getattr(config, "output_dimensionality", None),
            }
        )
        return self._handler(call_index, model, contents, config)


def _make_fake_client(handler) -> SimpleNamespace:
    return SimpleNamespace(models=_MockGeminiModelsEndpoint(handler))


def _topic_vector(text: str, dim: int = 384) -> list[float]:
    """Produce deterministic semantic-like unit vector skewed toward keywords in text."""
    lower = text.lower()
    vec = [0.01] * dim
    if "hybrid" in lower or "retrieval" in lower or "alpha" in lower:
        for i in range(0, 128):
            vec[i] = 1.0
    if "methodology" in lower or "chunk" in lower or "beta" in lower:
        for i in range(128, 256):
            vec[i] = 1.0
    if "limitations" in lower or "gamma" in lower or "conclusion" in lower:
        for i in range(256, dim):
            vec[i] = 1.0
    return vec


def test_gemini_provider_task_types_telemetry_and_normalization() -> None:
    """Gemini provider uses RETRIEVAL_DOCUMENT/RETRIEVAL_QUERY, 384 dims, and captures token telemetry."""
    spec = get_embedding_model_spec("gemini-embedding-001")

    def handler(_idx, _model, contents, _config):
        embeddings = [
            SimpleNamespace(
                values=_topic_vector(text, dim=384),
                statistics=SimpleNamespace(token_count=len(text.split()) + 2, truncated=False),
            )
            for text in contents
        ]
        return SimpleNamespace(
            embeddings=embeddings,
            metadata=SimpleNamespace(billable_character_count=sum(len(t) for t in contents)),
        )

    client = _make_fake_client(handler)
    provider = GeminiEmbeddingProvider(
        spec,
        api_key="fake-gemini-key",
        output_dimensionality=384,
        client=client,
    )

    vectors, telemetry = provider.embed_passages_with_telemetry(
        ["Hybrid retrieval chunk", "Methodology chunk sizes"],
        batch_size=1,
    )
    assert len(vectors) == 2
    assert telemetry["provider"] == "gemini"
    assert telemetry["model"] == "gemini-embedding-001"
    assert telemetry["dimension"] == 384
    assert telemetry["batches"] == 2
    assert telemetry["token_count"] > 0
    assert telemetry["billable_character_count"] > 0
    assert client.models.calls[0]["task_type"] == "RETRIEVAL_DOCUMENT"
    assert client.models.calls[0]["output_dimensionality"] == 384

    for vec in vectors:
        assert len(vec) == 384
        assert all(math.isfinite(v) for v in vec)
        norm = math.sqrt(sum(v * v for v in vec))
        assert 0.999 <= norm <= 1.001

    q_vec = provider.embed_query("What chunk sizes are studied in methodology?")
    assert len(q_vec) == 384
    assert client.models.calls[2]["task_type"] == "RETRIEVAL_QUERY"
    assert client.models.calls[2]["output_dimensionality"] == 384


def test_gemini_dimension_count_finite_and_config_validation() -> None:
    """Reject wrong configured dimension, response count mismatch, NaN, and zero-norm vectors."""
    spec = get_embedding_model_spec("gemini-embedding-001")

    with pytest.raises(BadRequestError, match="EMBEDDING_DIMENSION_MISMATCH|does not match"):
        GeminiEmbeddingProvider(spec, api_key="k", output_dimensionality=768)

    # Response count mismatch
    p_count = GeminiEmbeddingProvider(
        spec,
        api_key="k",
        client=_make_fake_client(
            lambda *_a: SimpleNamespace(
                embeddings=[SimpleNamespace(values=[0.5] * 384, statistics=None)]
            )
        ),
    )
    with pytest.raises(AppError, match="count mismatch"):
        p_count.embed_passages(["chunk1", "chunk2"], batch_size=2)

    # Non-finite vector
    bad_nan = [0.5] * 384
    bad_nan[10] = float("nan")
    p_nan = GeminiEmbeddingProvider(
        spec,
        api_key="k",
        client=_make_fake_client(
            lambda *_a: SimpleNamespace(
                embeddings=[SimpleNamespace(values=bad_nan, statistics=None)]
            )
        ),
    )
    with pytest.raises(AppError, match="non-finite"):
        p_nan.embed_passages(["chunk1"])

    # Zero-norm vector
    p_zero = GeminiEmbeddingProvider(
        spec,
        api_key="k",
        client=_make_fake_client(
            lambda *_a: SimpleNamespace(
                embeddings=[SimpleNamespace(values=[0.0] * 384, statistics=None)]
            )
        ),
    )
    with pytest.raises(AppError, match="zero L2 norm"):
        p_zero.embed_passages(["chunk1"])


def test_gemini_rate_limit_retries_backoff_and_auth_failure() -> None:
    """Transient 429 retries with exponential backoff; exhausted 429 raises 429; 403 does not retry."""
    spec = get_embedding_model_spec("gemini-embedding-001")
    sleeps: list[float] = []

    def flaky_handler(call_index, _model, contents, _config):
        if call_index < 2:
            raise genai_errors.APIError(
                429,
                {"error": {"message": "Quota exceeded"}},
            )
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=_topic_vector(t), statistics=None)
                for t in contents
            ],
            metadata=None,
        )

    p_recover = GeminiEmbeddingProvider(
        spec,
        api_key="k",
        max_retries=3,
        retry_base_delay=0.5,
        sleep_fn=sleeps.append,
        client=_make_fake_client(flaky_handler),
    )
    vectors = p_recover.embed_passages(["Retryable text"])
    assert len(vectors) == 1
    assert sleeps == [0.5, 1.0]

    # Exhausted 429
    p_exhaust = GeminiEmbeddingProvider(
        spec,
        api_key="k",
        max_retries=2,
        retry_base_delay=0.25,
        sleep_fn=lambda _s: None,
        client=_make_fake_client(
            lambda *_a: (_ for _ in ()).throw(
                genai_errors.APIError(429, {"error": {"message": "Too many requests"}})
            )
        ),
    )
    with pytest.raises(AppError) as rate_exc:
        p_exhaust.embed_passages(["Always throttled"])
    assert rate_exc.value.status_code == 429
    assert rate_exc.value.code == "GEMINI_RATE_LIMIT_EXCEEDED"

    # Non-retryable 403 auth failure fails immediately
    auth_calls = 0

    def auth_fail_handler(*_args):
        nonlocal auth_calls
        auth_calls += 1
        raise genai_errors.APIError(403, {"error": {"message": "API key invalid"}})

    p_auth = GeminiEmbeddingProvider(
        spec,
        api_key="bad-key-should-not-leak",
        max_retries=3,
        retry_base_delay=0.25,
        sleep_fn=lambda _s: None,
        client=_make_fake_client(auth_fail_handler),
    )
    with pytest.raises(AppError) as auth_exc:
        p_auth.embed_query("check auth")
    assert auth_exc.value.code == "GEMINI_AUTH_ERROR"
    assert auth_calls == 1
    assert "bad-key-should-not-leak" not in auth_exc.value.message

    # Timeout retries and raises 504
    p_timeout = GeminiEmbeddingProvider(
        spec,
        api_key="k",
        timeout_seconds=2.0,
        max_retries=1,
        retry_base_delay=0.1,
        sleep_fn=lambda _s: None,
        client=_make_fake_client(
            lambda *_a: (_ for _ in ()).throw(TimeoutError("upstream timed out"))
        ),
    )
    with pytest.raises(AppError) as timeout_exc:
        p_timeout.embed_query("slow query")
    assert timeout_exc.value.status_code == 504
    assert timeout_exc.value.code == "GEMINI_TIMEOUT"


def test_no_local_inference_or_fallback_allowed(monkeypatch) -> None:
    """EmbeddingService never imports sentence_transformers and rejects missing key cleanly."""
    import builtins

    real_import = builtins.__import__

    def guard_import(name, *args, **kwargs):
        if name.startswith("sentence_transformers") or name.startswith("torch"):
            raise AssertionError(f"Forbidden local ML import attempted: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guard_import)

    svc = EmbeddingService(Settings(_env_file=None, GEMINI_API_KEY="mock-key"))
    provider = svc.get_provider("gemini-embedding-001")
    assert isinstance(provider, GeminiEmbeddingProvider)
    assert svc.get_hardware_info()["execution_mode"] == "cloud_api"

    with pytest.raises(BadRequestError, match="local SentenceTransformer inference"):
        svc.get_provider("sentence-transformers/all-MiniLM-L6-v2")

    no_key_svc = EmbeddingService(Settings(_env_file=None, GEMINI_API_KEY=None))
    with pytest.raises(AppError) as exc_info:
        no_key_svc.get_provider("gemini-embedding-001")
    assert exc_info.value.code == "GEMINI_API_KEY_MISSING"


@pytest.fixture
def gemini_qdrant_env(
    tmp_path: Path,
) -> Generator[tuple[TestClient, QdrantVectorStore, object, object], None, None]:
    """FastAPI TestClient wired to SQLite, in-memory Qdrant, and controllable mocked Gemini client."""
    reset_engine()
    db_file = tmp_path / "phase6_gemini.db"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"

    settings = Settings(
        _env_file=None,
        APP_NAME="ResearchLens Phase 6 Test",
        APP_ENV="test",
        LOG_LEVEL="WARNING",
        DATABASE_URL=db_url,
        QDRANT_COLLECTION_PREFIX="researchlens",
        GEMINI_API_KEY="mock-gemini-key",
        EMBEDDING_PROVIDER="gemini",
        EMBEDDING_MODEL="gemini-embedding-001",
        EMBEDDING_DIMENSION=384,
        DEFAULT_EMBEDDING_MODEL="gemini-embedding-001",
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

    state = {"should_fail": False}

    def controllable_handler(_idx, _model, contents, _config):
        if state["should_fail"]:
            raise genai_errors.APIError(503, {"error": {"message": "Gemini temporary outage"}})
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(
                    values=_topic_vector(t, dim=384),
                    statistics=SimpleNamespace(token_count=len(t.split()), truncated=False),
                )
                for t in contents
            ],
            metadata=SimpleNamespace(billable_character_count=sum(len(t) for t in contents)),
        )

    spec = get_embedding_model_spec("gemini-embedding-001")
    provider = GeminiEmbeddingProvider(
        spec,
        api_key="mock-gemini-key",
        max_retries=0,
        client=_make_fake_client(controllable_handler),
    )

    qdrant_client = QdrantClient(":memory:")
    # Seed legacy MiniLM collection with 1 point to prove Phase 6 leaves it untouched and inspects it
    qdrant_client.create_collection(
        collection_name="researchlens_all_minilm_l6_v2",
        vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE),
    )
    qdrant_client.upsert(
        collection_name="researchlens_all_minilm_l6_v2",
        points=[
            models.PointStruct(
                id=str(uuid.uuid4()),
                vector=[0.1] * 384,
                payload={"document_id": "legacy-doc", "chunk_id": "legacy-chunk", "page_number": 1},
            )
        ],
        wait=True,
    )

    vector_store = QdrantVectorStore(settings, client=qdrant_client)
    embedding_service = EmbeddingService(settings)
    embedding_service.register_provider("gemini-embedding-001", provider)

    mock_storage = _InMemoryObjectStorage()
    app = create_app(settings_override=settings)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_object_storage] = lambda: mock_storage
    app.dependency_overrides[get_vector_store] = lambda: vector_store
    app.dependency_overrides[get_embedding_service] = lambda: embedding_service

    with TestClient(app) as client:
        yield client, vector_store, provider, state, TestingSession

    qdrant_client.close()
    engine.dispose()
    reset_engine()


def test_gemini_qdrant_isolation_failure_recovery_and_query_compat(
    gemini_qdrant_env: tuple,
) -> None:
    """Verify isolated collection, failed-doc retry without duplicates, telemetry, and query compatibility."""
    client, vector_store, provider, state, TestingSession = gemini_qdrant_env

    # Upload paper via API
    upload_resp = client.post(
        "/api/documents/upload?chunk_size=300&chunk_overlap=50",
        files=[("files", ("gemini_test.pdf", build_research_paper_pdf(), "application/pdf"))],
    )
    assert upload_resp.status_code == 201
    doc_id = upload_resp.json()["uploaded"][0]["document_id"]

    # 1. Fail on initial embedding attempt -> status must become FAILED, zero Gemini vectors created
    state["should_fail"] = True
    fail_resp = client.post(
        f"/api/embeddings/documents/{doc_id}/generate",
        json={"model_name": "gemini-embedding-001"},
    )
    assert fail_resp.status_code == 502

    with TestingSession() as session:
        doc_row = session.get(Document, uuid.UUID(doc_id))
        assert doc_row is not None
        assert doc_row.embedding_status == EmbeddingStatus.FAILED
        assert doc_row.embedding_error is not None

    # 2. Recover and retry -> completes without duplicates, creates researchlens_gemini_embedding_001_384
    state["should_fail"] = False
    ok_resp = client.post(
        f"/api/embeddings/documents/{doc_id}/generate",
        json={"model_name": "gemini-embedding-001"},
    )
    assert ok_resp.status_code == 200
    payload = ok_resp.json()
    assert payload["document"]["embedding_status"] == "COMPLETED"
    assert payload["document"]["embedding_model"] == "gemini-embedding-001"
    assert payload["document"]["embedding_collection"] == "researchlens_gemini_embedding_001_384"
    expected_chunks = payload["document"]["total_chunks"]
    assert payload["document"]["embedded_chunks_count"] == expected_chunks
    assert payload["document"]["qdrant_vector_count"] == expected_chunks

    exp = payload["experiment"]
    assert exp["hardware_info"]["provider"] == "gemini"
    assert exp["hardware_info"]["dimension"] == 384
    assert exp["hardware_info"]["token_usage"]["token_count"] > 0

    # 3. Retry again -> deterministic point IDs keep vector count identical (no duplicates)
    retry_resp = client.post(
        f"/api/embeddings/documents/{doc_id}/generate",
        json={"model_name": "gemini-embedding-001"},
    )
    assert retry_resp.status_code == 200
    assert retry_resp.json()["document"]["qdrant_vector_count"] == expected_chunks

    # 4. Legacy MiniLM collection remains intact & isolated alongside Gemini collection
    cols_resp = client.get("/api/embeddings/collections")
    assert cols_resp.status_code == 200
    cols_by_name = {c["collection_name"]: c for c in cols_resp.json()["collections"]}
    assert cols_by_name["researchlens_gemini_embedding_001_384"]["vectors_count"] == expected_chunks
    assert cols_by_name["researchlens_gemini_embedding_001_384"]["actual_dimension"] == 384
    assert cols_by_name["researchlens_all_minilm_l6_v2"]["vectors_count"] == 1
    assert cols_by_name["researchlens_all_minilm_l6_v2"]["status"] == "ready"

    # 5. Query / document embedding compatibility via Qdrant cosine search
    spec = get_embedding_model_spec("gemini-embedding-001")
    query_vec = provider.embed_query("What chunk sizes are evaluated in the methodology?")
    hits = vector_store.search_vectors(spec=spec, query_vector=query_vec, limit=3)
    assert len(hits) >= 1
    assert hits[0].document_id == doc_id
    assert hits[0].embedding_model == "gemini-embedding-001"
    assert hits[0].chunk_id
    assert hits[0].page_number in {1, 2, 3}
