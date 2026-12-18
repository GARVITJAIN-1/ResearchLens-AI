"""Opt-in runtime verification tests with real SentenceTransformers & persistent Qdrant on D:."""

import math
import os
from pathlib import Path
import shutil
import time
import uuid

from fastapi.testclient import TestClient
import pytest
from qdrant_client import QdrantClient
from sqlalchemy.orm import sessionmaker

from app.api.routes.documents import get_object_storage
from app.api.routes.embeddings import get_embedding_service, get_vector_store
from app.core.config import Settings
from app.database.base import Base
from app.database.session import build_engine, get_db, reset_engine
from app.main import create_app
from app.models.embedding_experiment import EmbeddingExperiment
from app.rag.embeddings import EmbeddingService
from app.rag.models_registry import list_embedding_models, preprocess_texts
from app.rag.vector_store import (
    QdrantVectorStore,
    build_vector_payload,
    generate_point_id,
)
from tests.pdf_fixtures import build_research_paper_pdf

RUN_REAL = os.getenv("RUN_REAL_MODEL_TESTS") == "1"

pytestmark = pytest.mark.skipif(
    not RUN_REAL,
    reason="Set RUN_REAL_MODEL_TESTS=1 to run live SentenceTransformer and persistent Qdrant tests.",
)

SAMPLE_CHUNKS = [
    "Hybrid retrieval combines dense semantic embeddings with sparse lexical matching to improve recall on technical terms.",
    "Page-aware recursive chunking preserves document boundaries and enables exact page-level citation provenance.",
    "Sentence-transformer bi-encoders project queries and passages into a shared cosine-normalized vector space.",
    "Cross-encoder rerankers score top-k candidate passages jointly with the query at higher computational cost.",
    "Multi-document synthesis requires tracking conflicting findings, datasets, and evaluation benchmarks across papers.",
]

SAMPLE_QUERIES = [
    "How does hybrid retrieval improve technical term recall?",
    "Why is page-aware chunking important for citations?",
    "What is the trade-off of cross-encoder reranking?",
]


def _assert_unit_finite_vectors(vectors: list[list[float]], expected_dim: int) -> None:
    for vec in vectors:
        assert len(vec) == expected_dim
        assert all(math.isfinite(val) for val in vec)
        norm = math.sqrt(sum(val * val for val in vec))
        assert 0.99 <= norm <= 1.01


def test_real_models_download_inference_and_prefixes() -> None:
    """Load all 3 real SentenceTransformer models on CPU/CUDA and verify inference & prefixes."""
    settings = Settings(_env_file=None, EMBEDDING_DEVICE="auto")
    service = EmbeddingService(settings)

    for spec in list_embedding_models():
        provider = service.get_provider(spec.model_name)

        t_load_start = time.perf_counter()
        _ = provider.embed_passages([SAMPLE_CHUNKS[0]], batch_size=1)
        load_plus_first = time.perf_counter() - t_load_start

        t_gen_start = time.perf_counter()
        chunk_vecs = provider.embed_passages(SAMPLE_CHUNKS, batch_size=5)
        gen_time = time.perf_counter() - t_gen_start

        query_vecs = [provider.embed_query(q) for q in SAMPLE_QUERIES]

        assert len(chunk_vecs) == 5
        assert len(query_vecs) == 3
        _assert_unit_finite_vectors(chunk_vecs, spec.dimension)
        _assert_unit_finite_vectors(query_vecs, spec.dimension)

        if spec.model_name == "intfloat/e5-base-v2":
            assert preprocess_texts(["chunk"], spec, mode="passage") == ["passage: chunk"]
            assert preprocess_texts(["ask"], spec, mode="query") == ["query: ask"]
        elif spec.model_name == "BAAI/bge-base-en-v1.5":
            assert preprocess_texts(["chunk"], spec, mode="passage") == ["chunk"]
            assert preprocess_texts(["ask"], spec, mode="query")[0].startswith(
                "Represent this sentence for searching relevant passages: "
            )

        avg_latency_ms = (gen_time / len(SAMPLE_CHUNKS)) * 1000
        hw = service.get_hardware_info()
        print(
            f"\n[MODEL] {spec.model_name} | dim={spec.dimension} | "
            f"load_time={getattr(provider, 'last_load_time_seconds', load_plus_first)}s | "
            f"gen_5_chunks={gen_time:.4f}s | avg_latency={avg_latency_ms:.2f}ms | "
            f"device={provider.device} | rss_mb={hw.get('rss_memory_mb')}"
        )


def test_persistent_qdrant_storage_across_restarts(tmp_path: Path) -> None:
    """Verify real persistent Qdrant collections survive client close/reopen on disk."""
    qdrant_dir = Path(os.getenv("QDRANT_TEST_DIR", str(tmp_path / "qdrant_persist")))
    if qdrant_dir.exists():
        shutil.rmtree(qdrant_dir, ignore_errors=True)
    qdrant_dir.mkdir(parents=True, exist_ok=True)

    settings = Settings(
        _env_file=None,
        QDRANT_COLLECTION_PREFIX="persist_verify",
        EMBEDDING_DEVICE="auto",
    )
    service = EmbeddingService(settings)
    store1 = QdrantVectorStore(settings, client=QdrantClient(path=str(qdrant_dir)))

    doc_id = uuid.uuid4()
    chunk_ids = [uuid.uuid4() for _ in SAMPLE_CHUNKS]

    try:
        for spec in list_embedding_models():
            provider = service.get_provider(spec.model_name)
            vecs = provider.embed_passages(SAMPLE_CHUNKS, batch_size=5)
            points = []
            for idx, (cid, vec) in enumerate(zip(chunk_ids, vecs)):
                pid = generate_point_id(doc_id, cid, spec.model_name)
                payload = build_vector_payload(
                    point_id=pid,
                    document_id=doc_id,
                    chunk_id=cid,
                    chunk_index=idx,
                    page_number=idx + 1,
                    title="Persistent Qdrant Verification Paper",
                    section_name=f"Section {idx + 1}",
                    embedding_model=spec.model_name,
                    metadata={"source": "runtime_verification"},
                )
                points.append((pid, vec, payload))

            col_name = store1.upsert_points(spec=spec, points=points)
            # Duplicate upsert must not increase vector count
            store1.upsert_points(spec=spec, points=points)
            assert store1.count_document_vectors(collection_name=col_name, document_id=doc_id) == 5

        store1.close()

        # Re-open fresh client against the exact same persistent directory
        store2 = QdrantVectorStore(settings, client=QdrantClient(path=str(qdrant_dir)))
        try:
            connected, cols, err = store2.inspect_collections()
            assert connected is True
            assert err is None
            assert len(cols) == 3
            assert all(c.exists and c.dimension_valid and c.vectors_count == 5 for c in cols)

            for spec in list_embedding_models():
                q_vec = service.get_provider(spec.model_name).embed_query(SAMPLE_QUERIES[0])
                hits = store2.search_vectors(spec=spec, query_vector=q_vec, limit=3)
                assert len(hits) == 3
                assert hits[0].document_id == str(doc_id)
                assert hits[0].title == "Persistent Qdrant Verification Paper"
                assert hits[0].embedding_model == spec.model_name

                col_name = store2.collection_name_for_model(spec.model_name)
                store2.delete_document_vectors(collection_name=col_name, document_id=doc_id)
                assert (
                    store2.count_document_vectors(collection_name=col_name, document_id=doc_id) == 0
                )
        finally:
            store2.close()
    finally:
        store1.close()
        shutil.rmtree(qdrant_dir, ignore_errors=True)


def test_end_to_end_pdf_upload_real_embeddings_qdrant_and_delete(tmp_path: Path) -> None:
    """Upload PDF -> extract chunks -> embed with all 3 models -> query Qdrant -> delete."""
    reset_engine()
    db_file = tmp_path / "e2e_real.db"
    upload_dir = tmp_path / "uploads"
    qdrant_dir = tmp_path / "qdrant_e2e"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"

    settings = Settings(
        _env_file=None,
        APP_NAME="ResearchLens E2E Runtime",
        APP_ENV="test",
        LOG_LEVEL="WARNING",
        DATABASE_URL=db_url,
        QDRANT_COLLECTION_PREFIX="e2e_rl",
        EMBEDDING_DEVICE="auto",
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

    from tests.test_documents_api import _InMemoryObjectStorage

    embedding_service = EmbeddingService(settings)
    vector_store = QdrantVectorStore(settings, client=QdrantClient(path=str(qdrant_dir)))
    mock_storage = _InMemoryObjectStorage()

    app = create_app(settings_override=settings)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_object_storage] = lambda: mock_storage
    app.dependency_overrides[get_embedding_service] = lambda: embedding_service
    app.dependency_overrides[get_vector_store] = lambda: vector_store

    try:
        with TestClient(app) as client:
            # 1. Upload actual PDF processed by Phase 2
            up_resp = client.post(
                "/api/documents/upload?chunk_size=300&chunk_overlap=50",
                files=[
                    ("files", ("e2e_paper.pdf", build_research_paper_pdf(), "application/pdf"))
                ],
            )
            assert up_resp.status_code == 201
            doc_id = up_resp.json()["uploaded"][0]["document_id"]

            # 2. Extract chunks
            chunks_resp = client.get(f"/api/documents/{doc_id}/chunks")
            assert chunks_resp.status_code == 200
            chunks = chunks_resp.json()["items"]
            assert len(chunks) >= 3
            chunk_id_to_page = {c["id"]: c["page_number"] for c in chunks}

            # 3-6. Generate/rebuild actual embeddings for all 3 models, store & retrieve
            for idx, spec in enumerate(list_embedding_models()):
                endpoint = "generate" if idx == 0 else "rebuild"
                emb_resp = client.post(
                    f"/api/embeddings/documents/{doc_id}/{endpoint}",
                    json={"model_name": spec.model_name},
                )
                assert emb_resp.status_code == 200
                emb_data = emb_resp.json()
                assert emb_data["document"]["embedding_status"] == "COMPLETED"
                assert emb_data["document"]["qdrant_vector_count"] == len(chunks)

                exp = emb_data["experiment"]
                print(
                    f"\n[E2E EXPERIMENT] model={exp['embedding_model']} v={exp['model_version']} | "
                    f"chunks={exp['num_chunks']} | vectors={exp['total_vector_count']} | "
                    f"time={exp['embedding_time_seconds']}s | hw={exp['hardware_info']}"
                )

                q_vec = embedding_service.get_provider(spec.model_name).embed_query(
                    "BETA_PAGE_TWO methodology chunk sizes"
                )
                hits = vector_store.search_vectors(
                    spec=spec, query_vector=q_vec, document_ids=[doc_id], limit=3
                )
                assert len(hits) >= 1
                for hit in hits:
                    assert hit.document_id == doc_id
                    assert hit.chunk_id in chunk_id_to_page
                    assert hit.page_number == chunk_id_to_page[hit.chunk_id]

            # Verify experiments stored in DB
            with TestingSession() as session:
                exps = session.query(EmbeddingExperiment).all()
                assert len(exps) == 3

            # 7-8. Delete document & verify vectors deleted from persistent Qdrant
            active_collection = vector_store.collection_name_for_model(
                list_embedding_models()[-1].model_name
            )
            del_resp = client.delete(f"/api/documents/{doc_id}")
            assert del_resp.status_code == 200
            assert (
                vector_store.count_document_vectors(
                    collection_name=active_collection,
                    document_id=doc_id,
                )
                == 0
            )
    finally:
        vector_store.close()
        engine.dispose()
        reset_engine()
        shutil.rmtree(qdrant_dir, ignore_errors=True)
