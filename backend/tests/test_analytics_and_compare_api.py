"""Offline integration tests for Research Analytics and Paper Comparison API endpoints."""

from __future__ import annotations

from collections.abc import Generator
import json
from pathlib import Path
from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.api.routes.analytics import get_eval_results_dir
from app.api.routes.conversations import (
    get_bm25_retriever,
    get_generation_provider,
)
from app.api.routes.embeddings import get_embedding_service, get_vector_store
from app.core.config import Settings
from app.database.base import Base
from app.database.session import build_engine, get_db, reset_engine
from app.main import create_app
from app.models import (
    Conversation,
    Document,
    DocumentChunk,
    EmbeddingExperiment,
    EmbeddingStatus,
    Message,
    MessageRole,
    ProcessingStatus,
)
from app.rag.bm25 import BM25Retriever
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.llm import GeminiGenerationProvider
from app.rag.models_registry import get_embedding_model_spec
from app.rag.vector_store import QdrantCollectionInfo, QdrantVectorStore, VectorSearchHit
from app.services.analytics_service import load_evaluation_analytics


class _CompareFakeGenAIClient:
    """Fake google-genai client returning deterministic grounded JSON or abstentions."""

    def __init__(self, abstained_doc_title: str | None = None) -> None:
        self._abstained_doc_title = abstained_doc_title
        self.models = self

    def embed_content(self, *, model: str, contents: list[str], config: object):
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[1.0] + [0.0] * 383, statistics=None)
                for _ in contents
            ]
        )

    def generate_content(self, *, model: str, contents: str, config: object):
        if self._abstained_doc_title and self._abstained_doc_title in contents:
            payload = {
                "abstained": True,
                "abstention_reason": "No limitations section was present in this paper.",
                "direct_evidence": [],
                "explanation": "Insufficient evidence to report limitations.",
                "conflicts_or_gaps": None,
                "used_citation_ids": [],
            }
        else:
            payload = {
                "abstained": False,
                "abstention_reason": None,
                "direct_evidence": [
                    {
                        "statement": "The study uses SWaT telemetry and correlation matrices [C1].",
                        "citation_ids": ["C1"],
                    }
                ],
                "explanation": "Evidence shows SWaT correlation matrices are used [C1].",
                "conflicts_or_gaps": None,
                "used_citation_ids": ["C1"],
            }
        return SimpleNamespace(
            text=json.dumps(payload),
            candidates=[
                SimpleNamespace(
                    finish_reason="STOP",
                    content=SimpleNamespace(parts=[SimpleNamespace(text=json.dumps(payload))]),
                )
            ],
            prompt_feedback=None,
            usage_metadata=SimpleNamespace(
                prompt_token_count=40,
                candidates_token_count=20,
                total_token_count=60,
                thoughts_token_count=0,
            ),
        )


class _FakeVectorStore(QdrantVectorStore):
    """Fake Qdrant store keyed by document_id."""

    def __init__(self, settings: Settings, chunks_by_doc: dict[str, list[DocumentChunk]]) -> None:
        super().__init__(settings)
        self._chunks_by_doc = chunks_by_doc
        self._healthy = True

    def check_health(self) -> tuple[bool, str | None]:
        return (self._healthy, None if self._healthy else "Qdrant test unavailable")

    def inspect_collections(self) -> tuple[bool, list[QdrantCollectionInfo], str | None]:
        count = sum(len(v) for v in self._chunks_by_doc.values())
        return (
            self._healthy,
            [
                QdrantCollectionInfo(
                    collection_name="researchlens_gemini_embedding_001_384",
                    model_name="gemini-embedding-001",
                    expected_dimension=384,
                    exists=True,
                    actual_dimension=384,
                    dimension_valid=True,
                    vectors_count=count,
                    status="green",
                )
            ],
            None if self._healthy else "Qdrant test unavailable",
        )

    def search_vectors(
        self,
        *,
        spec,
        query_vector,
        document_ids=None,
        limit=10,
    ) -> list[VectorSearchHit]:
        results: list[VectorSearchHit] = []
        allowed = {str(d) for d in (document_ids or [])}
        for doc_id, chunks in self._chunks_by_doc.items():
            if allowed and doc_id not in allowed:
                continue
            for chunk in chunks[:limit]:
                results.append(
                    VectorSearchHit(
                        point_id=str(chunk.id),
                        score=0.88,
                        chunk_id=str(chunk.id),
                        document_id=str(chunk.document_id),
                        page_number=chunk.page_number,
                        chunk_index=chunk.chunk_index,
                        title="Seeded Paper",
                        section_name=chunk.section_name,
                        embedding_model="gemini-embedding-001",
                        metadata={},
                    )
                )
        return results[:limit]


@pytest.fixture()
def offline_api_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Create isolated SQLite DB, seeded papers, evaluation directory, and mocked providers."""
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io")
    monkeypatch.setenv("QDRANT_API_KEY", "test-qdrant-key")

    settings = Settings(
        DATABASE_URL=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        GEMINI_API_KEY="test-key",
        QDRANT_URL="https://example.qdrant.io",
        QDRANT_API_KEY="test-qdrant-key",
        ALLOW_UNSCOPED_WORKSPACE_SEARCH=False,
    )
    engine = build_engine(settings.DATABASE_URL or "")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

    doc1 = Document(
        filename="paper1.pdf",
        original_filename="paper1.pdf",
        file_hash="a" * 64,
        file_size=1024,
        title="Paper One: SWaT Anomaly Detection",
        authors=["Alice"],
        publication_year=2025,
        total_pages=10,
        total_chunks=2,
        processing_status=ProcessingStatus.COMPLETED,
        storage_path="docs/paper1.pdf",
        embedding_status=EmbeddingStatus.COMPLETED,
        embedding_model="gemini-embedding-001",
        embedding_collection="researchlens_gemini_embedding_001_384",
        embedded_chunks_count=2,
    )
    doc2 = Document(
        filename="paper2.pdf",
        original_filename="paper2.pdf",
        file_hash="b" * 64,
        file_size=2048,
        title="Paper Two: GAN-LSTM Security",
        authors=["Bob"],
        publication_year=2026,
        total_pages=14,
        total_chunks=1,
        processing_status=ProcessingStatus.COMPLETED,
        storage_path="docs/paper2.pdf",
        embedding_status=EmbeddingStatus.COMPLETED,
        embedding_model="gemini-embedding-001",
        embedding_collection="researchlens_gemini_embedding_001_384",
        embedded_chunks_count=1,
    )
    with TestingSession() as db:
        db.add_all([doc1, doc2])
        db.flush()

        c1 = DocumentChunk(
            document_id=doc1.id,
            chunk_index=0,
            page_number=3,
            section_name="Methodology",
            content="Paper One uses SWaT telemetry and Pearson correlation matrices.",
            character_count=62,
            token_count=12,
        )
        c2 = DocumentChunk(
            document_id=doc1.id,
            chunk_index=1,
            page_number=9,
            section_name="Limitations",
            content="Paper One evaluates only single-stage sensor attacks.",
            character_count=53,
            token_count=9,
        )
        c3 = DocumentChunk(
            document_id=doc2.id,
            chunk_index=0,
            page_number=4,
            section_name="Method",
            content="Paper Two uses a GAN-LSTM architecture on the SWaT dataset.",
            character_count=59,
            token_count=11,
        )
        db.add_all([c1, c2, c3])

        exp_ok = EmbeddingExperiment(
            document_id=doc1.id,
            embedding_model="gemini-embedding-001",
            model_version="v1",
            collection_name="researchlens_gemini_embedding_001_384",
            num_documents=1,
            num_chunks=2,
            embedding_time_seconds=6.5,
            total_vector_count=2,
            status="COMPLETED",
        )
        exp_fail = EmbeddingExperiment(
            document_id=doc2.id,
            embedding_model="gemini-embedding-001",
            model_version="v1",
            collection_name="researchlens_gemini_embedding_001_384",
            num_documents=1,
            num_chunks=1,
            embedding_time_seconds=2.0,
            total_vector_count=0,
            status="FAILED",
            error_message="Transient timeout",
        )
        db.add_all([exp_ok, exp_fail])

        convo = Conversation(title="Test Session", document_scope_ids=[str(doc1.id)])
        db.add(convo)
        db.flush()
        db.add_all(
            [
                Message(
                    conversation_id=convo.id,
                    role=MessageRole.ASSISTANT,
                    content="Grounded reply",
                    abstained=False,
                    rag_metadata_json={
                        "retrieval_strategy": "hybrid",
                        "retrieval_latency_ms": 420.0,
                        "generation_latency_ms": 910.0,
                        "total_tokens": 150,
                    },
                ),
                Message(
                    conversation_id=convo.id,
                    role=MessageRole.ASSISTANT,
                    content="Empty scope abstention",
                    abstained=True,
                    rag_metadata_json={
                        "retrieval_strategy": "hybrid",
                        "retrieval_latency_ms": 0.0,
                        "generation_latency_ms": 0.0,
                        "total_tokens": 0,
                    },
                ),
            ]
        )
        db.commit()
        chunks_by_doc = {str(doc1.id): [c1, c2], str(doc2.id): [c3]}
        doc1_id, doc2_id = doc1.id, doc2.id

    eval_dir = tmp_path / "eval_results"
    eval_dir.mkdir(parents=True, exist_ok=True)
    (eval_dir / "hybrid_rrf_v1_test.json").write_text(
        json.dumps(
            {
                "experiment_name": "phase8_3_hybrid_test",
                "retrieval_mode": "hybrid_rrf",
                "benchmark_sha256": "E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7",
                "summary": {
                    "answerable_evaluated_questions": 35,
                    "succeeded_questions": 35,
                    "failed_questions_count": 0,
                },
                "aggregate_metrics": {
                    "recall_at_1": 0.31,
                    "recall_at_5": 0.6233,
                    "recall_at_10": 0.7387,
                    "mrr_at_10": 0.6886,
                    "ndcg_at_10": 0.6302,
                    "hit_rate_at_5": 0.8286,
                    "hit_rate_at_10": 0.9143,
                    "doc_recall_at_10": 0.9752,
                },
                "latency_ms": {"total_ms": {"p50_ms": 1314.0}},
            }
        ),
        encoding="utf-8",
    )

    fake_client = _CompareFakeGenAIClient(abstained_doc_title="Paper Two")
    emb_provider = GeminiEmbeddingProvider(
        get_embedding_model_spec("gemini-embedding-001"),
        api_key="test-key",
        client=fake_client,
    )
    emb_service = EmbeddingService(settings)
    emb_service.register_provider("gemini-embedding-001", emb_provider)
    gen_provider = GeminiGenerationProvider(settings, client=fake_client)
    vector_store = _FakeVectorStore(settings, chunks_by_doc)
    bm25_retriever = BM25Retriever(settings)

    app = create_app(settings_override=settings)

    def _override_db() -> Generator:
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_embedding_service] = lambda: emb_service
    app.dependency_overrides[get_vector_store] = lambda: vector_store
    app.dependency_overrides[get_bm25_retriever] = lambda: bm25_retriever
    app.dependency_overrides[get_generation_provider] = lambda: gen_provider
    app.dependency_overrides[get_eval_results_dir] = lambda: eval_dir

    with TestClient(app) as client:
        yield client, doc1_id, doc2_id, TestingSession, eval_dir

    reset_engine()
    engine.dispose()


def test_analytics_aggregates_real_corpus_telemetry_and_eval_separately(offline_api_env) -> None:
    client, _doc1_id, _doc2_id, _TestingSession, _eval_dir = offline_api_env
    res = client.get("/api/analytics")
    assert res.status_code == 200
    data = res.json()

    # Corpus counts match seeded Neon/SQLite records exactly
    assert data["corpus"]["total_documents"] == 2
    assert data["corpus"]["completed_documents"] == 2
    assert data["corpus"]["total_pages"] == 24
    assert data["corpus"]["total_chunks"] == 3
    assert data["corpus"]["actual_chunk_rows"] == 3
    assert data["corpus"]["embedded_chunks"] == 3

    # Embedding telemetry is strictly separated from live RAG query telemetry
    assert data["embedding_telemetry"]["total_runs"] == 2
    assert data["embedding_telemetry"]["completed_runs"] == 1
    assert data["embedding_telemetry"]["failed_runs"] == 1
    assert data["embedding_telemetry"]["median_embedding_time_seconds"] == pytest.approx(6.5)

    # Pre-retrieval 0.0ms abstention is excluded from executed retrieval latency median
    assert data["rag_telemetry"]["total_assistant_turns"] == 2
    assert data["rag_telemetry"]["executed_retrieval_turns"] == 1
    assert data["rag_telemetry"]["abstained_turns"] == 1
    assert data["rag_telemetry"]["median_retrieval_latency_ms"] == pytest.approx(420.0)
    assert data["rag_telemetry"]["median_generation_latency_ms"] == pytest.approx(910.0)

    # Historical evaluation metrics parsed from JSON
    assert data["evaluation"]["primary_eval_run"]["retrieval_mode"] == "hybrid_rrf"
    assert data["evaluation"]["primary_eval_run"]["recall_at_5"] == pytest.approx(0.6233)


def test_analytics_returns_honest_nulls_when_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'empty.db').as_posix()}")
    settings = Settings(_env_file=None, DATABASE_URL=f"sqlite:///{(tmp_path / 'empty.db').as_posix()}")
    engine = build_engine(settings.DATABASE_URL or "")
    Base.metadata.create_all(bind=engine)
    EmptySession = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

    app = create_app(settings_override=settings)
    empty_eval = tmp_path / "missing_eval"

    def _override_db():
        with EmptySession() as db:
            yield db

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_eval_results_dir] = lambda: empty_eval
    app.dependency_overrides[get_vector_store] = lambda: _FakeVectorStore(settings, {})

    with TestClient(app) as client:
        res = client.get("/api/analytics")
        assert res.status_code == 200
        data = res.json()
        assert data["corpus"]["total_documents"] == 0
        assert data["corpus"]["total_pages"] == 0
        assert data["rag_telemetry"]["median_retrieval_latency_ms"] is None
        assert data["embedding_telemetry"]["median_embedding_time_seconds"] is None
        assert data["evaluation"]["primary_eval_run"] is None
        assert data["evaluation"]["runs"] == []

    engine.dispose()


def test_repo_evaluation_results_loader_parses_real_reports() -> None:
    summary = load_evaluation_analytics()
    assert summary.error is None
    assert len(summary.runs) >= 3
    assert summary.primary_eval_run is not None
    assert summary.primary_eval_run.recall_at_5 is not None


def test_compare_endpoint_validates_and_runs_per_paper_grounded_comparison(offline_api_env) -> None:
    client, doc1_id, doc2_id, TestingSession, _eval_dir = offline_api_env

    # Reject identical paper slots
    same_res = client.post(
        "/api/compare",
        json={
            "paper_1_id": str(doc1_id),
            "paper_2_id": str(doc1_id),
            "dimension": "methodology",
        },
    )
    assert same_res.status_code == 422

    # Missing paper returns 404
    missing_res = client.post(
        "/api/compare",
        json={
            "paper_1_id": str(doc1_id),
            "paper_2_id": str(uuid.uuid4()),
            "dimension": "methodology",
        },
    )
    assert missing_res.status_code == 404

    # Compare Paper 1 (grounded) vs Paper 2 (abstained in fake Gemini for limitations)
    cmp_res = client.post(
        "/api/compare",
        json={
            "paper_1_id": str(doc1_id),
            "paper_2_id": str(doc2_id),
            "dimension": "limitations",
            "retrieval_strategy": "hybrid",
        },
    )
    assert cmp_res.status_code == 200
    body = cmp_res.json()
    assert body["dimension"] == "limitations"
    assert body["paper_1"]["answer"]["abstained"] is False
    assert body["paper_1"]["answer"]["citations"][0]["document_id"] == str(doc1_id)
    assert body["paper_1"]["answer"]["citations"][0]["verified"] is True

    assert body["paper_2"]["answer"]["abstained"] is True
    assert body["paper_2"]["answer"]["citations"] == []

    # Stateless comparison must NOT create extra conversation rows
    with TestingSession() as db:
        assert db.query(Conversation).count() == 1
