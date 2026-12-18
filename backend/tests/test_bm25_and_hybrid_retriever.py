"""Offline unit and mocked integration tests for Phase 8.3 BM25 and Hybrid RRF retrieval."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.database.base import Base
from app.models.document import Document, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from app.rag.bm25 import (
    BM25CorpusChunk,
    BM25CorpusIndex,
    BM25Retriever,
    BM25SearchHit,
    normalize_lexical_text,
    tokenize_technical_text,
)
from app.rag.contracts import HybridRetrieverProtocol
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.hybrid_retriever import HybridRetriever, fuse_rrf
from app.rag.models_registry import get_embedding_model_spec
from app.rag.vector_store import QdrantVectorStore, VectorSearchHit
from evaluation.experiments.baseline_dense_eval import FROZEN_BENCHMARK_SHA256
from evaluation.experiments.bm25_and_hybrid_eval import (
    BM25HybridEvalConfig,
    build_three_way_comparison,
    load_preserved_dense_baseline,
    run_bm25_only_evaluation,
    run_hybrid_rrf_evaluation,
    write_phase83_reports,
)


class _SpyGenAIModels:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def embed_content(self, *, model: str, contents: list[str], config: object) -> SimpleNamespace:
        self.calls.append(
            {
                "model": model,
                "contents": list(contents),
                "task_type": getattr(config, "task_type", None),
                "output_dimensionality": getattr(config, "output_dimensionality", None),
            }
        )
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(
                    values=[1.0] + [0.0] * 383,
                    statistics=SimpleNamespace(token_count=6, truncated=False),
                )
            ]
        )


class _SpyGenAIClient:
    def __init__(self) -> None:
        self.models = _SpyGenAIModels()


class _SpyQdrantClient:
    def __init__(self, corpus_points: list[tuple[str, str, int, int, float, str]]) -> None:
        self.query_calls: list[dict] = []
        self._corpus_points = corpus_points

    def collection_exists(self, collection_name: str) -> bool:
        return collection_name == "researchlens_gemini_embedding_001_384"

    def get_collection(self, collection_name: str) -> SimpleNamespace:
        return SimpleNamespace(
            config=SimpleNamespace(params=SimpleNamespace(vectors=SimpleNamespace(size=384)))
        )

    def query_points(
        self,
        *,
        collection_name: str,
        query: list[float],
        query_filter: object,
        limit: int,
        with_payload: bool,
    ) -> SimpleNamespace:
        self.query_calls.append(
            {
                "collection_name": collection_name,
                "query_filter": query_filter,
                "limit": limit,
            }
        )
        points = [
            SimpleNamespace(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{did}:{cid}:{idx}")),
                score=score,
                payload={
                    "document_id": did,
                    "chunk_id": cid,
                    "chunk_index": cidx,
                    "page_number": page,
                    "title": title,
                    "section_name": "Section",
                    "embedding_model": "gemini-embedding-001",
                    "metadata": {},
                },
            )
            for idx, (cid, did, page, cidx, score, title) in enumerate(self._corpus_points[:limit])
        ]
        return SimpleNamespace(points=points)


def _sqlite_session() -> Session:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)()


# ---------------------------------------------------------------------------
# Tokenizer, soft hyphen, and Okapi BM25 unit tests
# ---------------------------------------------------------------------------


def test_tokenizer_preserves_technical_identifiers_and_normalizes_soft_hyphens() -> None:
    text = (
        "In Section 5.2, P501 and UV401 correlate, while DPIT-301 and LIT- 301 alter VAE-LSTM (115). "
        "Lower recall creates nega\xad tive water \ufb02ow rates."
    )
    normalized = normalize_lexical_text(text)
    assert "LIT-301" in normalized
    assert "negative" in normalized
    assert "water flow rates" in normalized

    tokens = tokenize_technical_text(text)
    for expected in [
        "5.2",
        "p501",
        "uv401",
        "dpit-301",
        "dpit",
        "301",
        "lit-301",
        "lit",
        "vae-lstm",
        "vae",
        "lstm",
        "115",
        "negative",
        "flow",
    ]:
        assert expected in tokens
    # P501 and UV401 must remain intact and not be mangled into single-letter tokens
    assert "p" not in tokens
    assert "uv" not in tokens


def test_bm25_exact_math_ranking_and_edge_cases() -> None:
    # Empty corpus & whitespace-only queries
    empty_idx = BM25CorpusIndex([])
    assert empty_idx.search("SWaT DPIT-301") == []

    blank_idx = BM25CorpusIndex(
        [BM25CorpusChunk("c0", "d0", 0, 1, None, None, "   ---   ")]
    )
    assert blank_idx.search("SWaT") == []

    chunks = [
        BM25CorpusChunk("c1", "d1", 0, 7, "Pinto", "4.2", "Retain zero variance P501 UV401 sensors in SWaT."),
        BM25CorpusChunk("c2", "d2", 0, 5, "Siddique", "3.2", "Chi-Square preprocessing removes features in SWaT."),
        BM25CorpusChunk("c3", "d1", 1, 14, "Pinto", "Step 1", "Combine 51 original 40 RWSF 15 TF into 115 features."),
    ]
    idx = BM25CorpusIndex(chunks, k1=1.5, b=0.75)

    assert idx.search("") == []
    assert idx.search("   !!!   ") == []

    # Verify RSJ positive IDF formula: log((3 - 1 + 0.5) / (1 + 0.5) + 1.0) = log(2.5/1.5 + 1)
    expected_p501_idf = math.log(((3 - 1 + 0.5) / (1 + 0.5)) + 1.0)
    assert idx.idf_table["p501"] == pytest.approx(expected_p501_idf)
    assert all(v > 0.0 for v in idx.idf_table.values())

    hits = idx.search("Why did Pinto retain P501 and UV401?", limit=5)
    assert hits[0].chunk_id == "c1"

    # Document filtering restricts results strictly to matching document_id
    filtered = idx.search("SWaT features", document_ids=["d2"], limit=5)
    assert [h.document_id for h in filtered] == ["d2"]


def test_bm25_neon_loader_filters_completed_and_invalidates_on_mutations() -> None:
    db = _sqlite_session()
    doc_done = Document(
        filename="a.pdf",
        original_filename="a.pdf",
        file_hash="a" * 64,
        file_size=100,
        mime_type="application/pdf",
        title="Completed Paper",
        total_pages=2,
        total_chunks=1,
        processing_status=ProcessingStatus.COMPLETED,
        storage_path="docs/a.pdf",
    )
    doc_pending = Document(
        filename="b.pdf",
        original_filename="b.pdf",
        file_hash="b" * 64,
        file_size=100,
        mime_type="application/pdf",
        title="Pending Paper",
        total_pages=1,
        total_chunks=1,
        processing_status=ProcessingStatus.PROCESSING,
        storage_path="docs/b.pdf",
    )
    db.add_all([doc_done, doc_pending])
    db.flush()

    chunk_done = DocumentChunk(
        document_id=doc_done.id,
        chunk_index=0,
        page_number=1,
        section_name="Sec 1",
        content="Initial DPIT-301 sensor signal",
        character_count=30,
        token_count=5,
        chunk_metadata={},
    )
    chunk_pending = DocumentChunk(
        document_id=doc_pending.id,
        chunk_index=0,
        page_number=1,
        section_name="Sec 1",
        content="Pending DPIT-301 should never appear",
        character_count=36,
        token_count=5,
        chunk_metadata={},
    )
    db.add_all([chunk_done, chunk_pending])
    db.commit()

    retriever = BM25Retriever(Settings(DATABASE_URL="sqlite+pysqlite:///:memory:"))
    first_hits = retriever.search(db=db, query="DPIT-301", limit=10)
    assert [h.chunk_id for h in first_hits] == [str(chunk_done.id)]

    # Simulate reprocessing: same doc count, but old chunk deleted & new chunk inserted with new text
    db.delete(chunk_done)
    db.flush()
    new_chunk = DocumentChunk(
        document_id=doc_done.id,
        chunk_index=0,
        page_number=2,
        section_name="Sec 5.2",
        content="Reprocessed WADI recall Section 5.2 tau=0.65",
        character_count=44,
        token_count=7,
        chunk_metadata={},
    )
    doc_done.updated_at = datetime.now(timezone.utc) + timedelta(seconds=5)
    db.add(new_chunk)
    db.commit()

    # Watermark invalidates automatically without manual clear!
    assert retriever.search(db=db, query="DPIT-301", limit=10) == []
    reprocessed_hits = retriever.search(db=db, query="Section 5.2 WADI", limit=10)
    assert [h.chunk_id for h in reprocessed_hits] == [str(new_chunk.id)]

    # Upload a new completed doc -> index updates automatically
    doc2 = Document(
        filename="c.pdf",
        original_filename="c.pdf",
        file_hash="c" * 64,
        file_size=120,
        mime_type="application/pdf",
        title="New Paper",
        total_pages=1,
        total_chunks=1,
        processing_status=ProcessingStatus.COMPLETED,
        storage_path="docs/c.pdf",
    )
    db.add(doc2)
    db.flush()
    chunk2 = DocumentChunk(
        document_id=doc2.id,
        chunk_index=0,
        page_number=1,
        section_name="Intro",
        content="Brand new MGD threshold alpha",
        character_count=29,
        token_count=5,
        chunk_metadata={},
    )
    db.add(chunk2)
    db.commit()
    assert retriever.search(db=db, query="MGD alpha", limit=10)[0].chunk_id == str(chunk2.id)

    # Delete doc2 -> index invalidates and drops chunk2
    db.delete(doc2)
    db.commit()
    assert retriever.search(db=db, query="MGD alpha", limit=10) == []
    db.close()


# ---------------------------------------------------------------------------
# RRF fusion, deduplication, deterministic ties, and provenance tests
# ---------------------------------------------------------------------------


def test_rrf_formula_deduplication_ties_and_provenance() -> None:
    d_hits = [
        VectorSearchHit("pt1", 0.90, "d1", "c_dense_only", 0, 1, "Title 1", "Sec A", "gemini-embedding-001", {}),
        # Duplicate c_both inside dense list; rank 2 must count, rank 3 must be dropped
        VectorSearchHit("pt2", 0.85, "d2", "c_both", 1, 4, None, "Sec B", "gemini-embedding-001", {}),
        VectorSearchHit("pt2b", 0.84, "d2", "c_both", 1, 4, None, "Sec B", "gemini-embedding-001", {}),
        VectorSearchHit("pt3", 0.80, "d3", "c_tie_a", 0, 2, "Title 3", None, "gemini-embedding-001", {}),
    ]
    b_hits = [
        BM25SearchHit("c_both", "d2", 1, 4, "Title 2", "Sec B", 12.5, 1),
        BM25SearchHit("c_bm25_only", "d4", 2, 9, "Title 4", "Sec C", 10.0, 2),
        # Duplicate inside BM25 list
        BM25SearchHit("c_bm25_only", "d4", 2, 9, "Title 4", "Sec C", 9.0, 3),
        BM25SearchHit("c_tie_b", "d5", 0, 3, "Title 5", "Sec D", 8.0, 4),
    ]

    fused, d_drop, b_drop = fuse_rrf(
        dense_hits=d_hits,
        bm25_hits=b_hits,
        k_rrf=60,
        dense_weight=1.0,
        bm25_weight=1.0,
        top_k=10,
    )
    assert d_drop == 1
    assert b_drop == 1
    assert [h.chunk_id for h in fused] == ["c_both", "c_dense_only", "c_bm25_only", "c_tie_a", "c_tie_b"]

    top = fused[0]
    assert top.rrf_score == pytest.approx((1.0 / 62) + (1.0 / 61))
    assert top.dense_score == 0.85
    assert top.dense_rank == 2
    assert top.bm25_score == 12.5
    assert top.bm25_rank == 1
    assert top.retrieval_sources == ["dense", "bm25"]
    # Title backfilled cleanly from BM25 hit when dense title was None
    assert top.title == "Title 2"
    assert top.page_number == 4

    # Deterministic tie-breaking: dense_only rank 1 vs bm25_only rank 1 have identical RRF=1/61
    tie_fused, _, _ = fuse_rrf(
        dense_hits=[VectorSearchHit("p1", 0.9, "d1", "c_z", 0, 1, "T1", "S1", "gemini-embedding-001", {})],
        bm25_hits=[BM25SearchHit("c_a", "d2", 0, 1, "T2", "S2", 5.0, 1)],
        k_rrf=60,
    )
    # Dense rank=1 beats dense=None in tie-break, regardless of chunk_id order
    assert [h.chunk_id for h in tie_fused] == ["c_z", "c_a"]


# ---------------------------------------------------------------------------
# HybridRetriever integration & Phase 8.3 mocked evaluation runner tests
# ---------------------------------------------------------------------------


def _seed_frozen_benchmark_chunks(db: Session, questions: list[dict]) -> list[tuple[str, str, int, int, float, str]]:
    """Populate SQLite with all referenced docs and chunks from frozen benchmark_v1.json."""
    by_doc: dict[str, set[tuple[str, int]]] = {}
    for q in questions:
        for cid in q["relevant_chunk_ids"]:
            did = q["relevant_document_ids"][0]
            # For multi-doc questions, place chunks across listed doc IDs cleanly
            page = q["relevant_page_numbers"][0]
            by_doc.setdefault(did, set()).add((cid, page))

    # Build docs using unique IDs from questions
    doc_ids = sorted({did for q in questions for did in q["relevant_document_ids"]})
    chunk_seen: set[str] = set()
    qdrant_points: list[tuple[str, str, int, int, float, str]] = []

    for doc_idx, did in enumerate(doc_ids):
        doc = Document(
            id=uuid.UUID(did),
            filename=f"doc_{doc_idx}.pdf",
            original_filename=f"doc_{doc_idx}.pdf",
            file_hash=f"{doc_idx}" * 64,
            file_size=1000,
            mime_type="application/pdf",
            title=f"Paper {doc_idx}",
            total_pages=20,
            total_chunks=20,
            processing_status=ProcessingStatus.COMPLETED,
            storage_path=f"docs/{doc_idx}.pdf",
        )
        db.add(doc)
    db.flush()

    cidx_counter: dict[str, int] = {}
    for q in questions:
        if q["question_category"] == "unanswerable":
            continue
        for pos, cid in enumerate(q["relevant_chunk_ids"]):
            if cid in chunk_seen:
                continue
            chunk_seen.add(cid)
            did = q["relevant_document_ids"][min(pos, len(q["relevant_document_ids"]) - 1)]
            page = q["relevant_page_numbers"][min(pos, len(q["relevant_page_numbers"]) - 1)]
            cidx = cidx_counter.get(did, 0)
            cidx_counter[did] = cidx + 1
            text_body = f"Question topic terms from {q['question_id']}: {q['question']}"
            db.add(
                DocumentChunk(
                    id=uuid.UUID(cid),
                    document_id=uuid.UUID(did),
                    chunk_index=cidx,
                    page_number=page,
                    section_name="Section",
                    content=text_body,
                    character_count=len(text_body),
                    token_count=len(text_body.split()),
                    chunk_metadata={},
                )
            )
            qdrant_points.append((cid, did, page, cidx, 0.9 - len(qdrant_points) * 0.001, "Paper"))
    db.commit()
    return qdrant_points


def test_hybrid_retriever_protocol_and_mocked_eval_isolation(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    frozen_path = repo_root / "evaluation" / "datasets" / "benchmark_v1.json"
    preserved_dense_path = (
        repo_root / "evaluation" / "results" / "baseline_dense_v1_20261217T160010Z.json"
    )
    bench_raw = json.loads(frozen_path.read_text(encoding="utf-8"))

    db = _sqlite_session()
    qdrant_points = _seed_frozen_benchmark_chunks(db, bench_raw["questions"])

    genai_client = _SpyGenAIClient()
    qdrant_client = _SpyQdrantClient(corpus_points=qdrant_points[:25])

    settings = Settings(
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        EMBEDDING_PROVIDER="gemini",
        EMBEDDING_MODEL="gemini-embedding-001",
        EMBEDDING_DIMENSION=384,
        GEMINI_API_KEY="fake-key",
        QDRANT_URL="https://fake-qdrant.example.com",
        QDRANT_API_KEY="fake-qdrant-key",
        QDRANT_COLLECTION_PREFIX="researchlens",
        HYBRID_CANDIDATE_K=25,
        RRF_K=60,
        RETRIEVAL_TOP_K=10,
    )
    spec = get_embedding_model_spec("gemini-embedding-001")
    provider = GeminiEmbeddingProvider(spec, api_key="fake-key", output_dimensionality=384, client=genai_client)
    emb_svc = EmbeddingService(settings)
    emb_svc.register_provider("gemini-embedding-001", provider)
    vec_store = QdrantVectorStore(settings, client=qdrant_client)

    # Confirm HybridRetriever conforms cleanly to HybridRetrieverProtocol
    hybrid = HybridRetriever(
        settings=settings,
        embedding_service=emb_svc,
        vector_store=vec_store,
        db=db,
    )
    assert callable(getattr(hybrid, "retrieve", None))
    proto_hits = hybrid.retrieve("SWaT Section 5.2", top_k=5)
    assert len(proto_hits) <= 5
    assert "rrf_score" in proto_hits[0]
    genai_client.models.calls.clear()
    qdrant_client.query_calls.clear()

    cfg = BM25HybridEvalConfig(
        benchmark_path=frozen_path,
        expected_sha256=FROZEN_BENCHMARK_SHA256,
        dense_baseline_path=preserved_dense_path,
        results_dir=tmp_path,
    )

    bm25_report = run_bm25_only_evaluation(db=db, config=cfg, settings=settings)
    hybrid_report = run_hybrid_rrf_evaluation(
        db=db,
        config=cfg,
        settings=settings,
        embedding_service=emb_svc,
        vector_store=vec_store,
    )

    assert bm25_report["summary"]["answerable_evaluated_questions"] == 35
    assert bm25_report["summary"]["succeeded_questions"] == 35
    assert hybrid_report["summary"]["answerable_evaluated_questions"] == 35
    assert hybrid_report["summary"]["succeeded_questions"] == 35

    # Verify strict query isolation & retrieval parameters during hybrid eval
    assert len(genai_client.models.calls) == 35
    assert len(qdrant_client.query_calls) == 35
    answerable_qs = [q for q in bench_raw["questions"] if q["question_category"] != "unanswerable"]
    for call, qcall, q in zip(genai_client.models.calls, qdrant_client.query_calls, answerable_qs):
        assert call["task_type"] == "RETRIEVAL_QUERY"
        assert call["contents"] == [" ".join(q["question"].split()).strip()]
        assert q["expected_answer"] not in call["contents"][0]
        assert qcall["query_filter"] is None
        assert qcall["limit"] == 25

    # Load preserved dense baseline without mutating it and build 3-way comparison
    dense_baseline = load_preserved_dense_baseline(
        preserved_dense_path,
        expected_benchmark_sha256=FROZEN_BENCHMARK_SHA256,
    )
    comp = build_three_way_comparison(
        dense_baseline_report=dense_baseline,
        bm25_report=bm25_report,
        hybrid_report=hybrid_report,
    )
    assert len(comp["zero_hit_recovery"]) == 6

    outputs = write_phase83_reports(
        bm25_report=bm25_report,
        hybrid_report=hybrid_report,
        comparison=comp,
        results_dir=tmp_path,
        timestamp_slug="mocktest",
    )
    assert all(path.exists() for path in outputs.values())
    db.close()


def test_eval_rejects_modified_benchmark_hash(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    frozen_path = repo_root / "evaluation" / "datasets" / "benchmark_v1.json"
    tampered = json.loads(frozen_path.read_text(encoding="utf-8"))
    tampered["description"] = "MODIFIED"
    tampered_path = tmp_path / "tampered.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")

    db = _sqlite_session()
    with pytest.raises(ValueError, match="Benchmark SHA-256 mismatch"):
        run_bm25_only_evaluation(
            db=db,
            config=BM25HybridEvalConfig(
                benchmark_path=tampered_path,
                expected_sha256=FROZEN_BENCHMARK_SHA256,
            ),
        )
    db.close()
