"""Offline unit tests for Phase 8 retrieval metrics and baseline dense evaluator."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace
import uuid

import pytest

from app.core.config import Settings
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.models_registry import get_embedding_model_spec
from app.rag.vector_store import QdrantVectorStore
from evaluation.experiments.baseline_dense_eval import (
    EXPECTED_COLLECTION_NAME,
    FROZEN_BENCHMARK_SHA256,
    BaselineEvalConfig,
    compute_sha256_upper,
    run_baseline_dense_evaluation,
    write_baseline_reports,
)
from evaluation.metrics.retrieval_metrics import (
    aggregate_metric_rows,
    build_question_grade_map,
    compute_doc_recall_at_k,
    deduplicate_hits_by_chunk_id,
    deduplicate_preserving_order,
    evaluate_question_ranking,
    hit_rate_at_k,
    is_binary_relevant_question,
    mrr_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    summarize_latencies_ms,
)


class _DummyHit:
    def __init__(self, chunk_id: str, document_id: str) -> None:
        self.chunk_id = chunk_id
        self.document_id = document_id


class _FakeGenAIModels:
    def __init__(self, *, vector_override: list[float] | None = None, fail_query_substr: str | None = None) -> None:
        self.calls: list[dict] = []
        self._vector_override = vector_override
        self._fail_query_substr = fail_query_substr

    def embed_content(self, *, model: str, contents: list[str], config: object) -> SimpleNamespace:
        self.calls.append(
            {
                "model": model,
                "contents": list(contents),
                "task_type": getattr(config, "task_type", None),
                "output_dimensionality": getattr(config, "output_dimensionality", None),
            }
        )
        if self._fail_query_substr and any(self._fail_query_substr in c for c in contents):
            raise RuntimeError("Simulated Gemini failure")
        vec = (
            list(self._vector_override)
            if self._vector_override is not None
            else [1.0] + [0.0] * 383
        )
        return SimpleNamespace(
            embeddings=[SimpleNamespace(values=vec, statistics=SimpleNamespace(token_count=8, truncated=False))]
        )


class _FakeGenAIClient:
    def __init__(self, *, vector_override: list[float] | None = None, fail_query_substr: str | None = None) -> None:
        self.models = _FakeGenAIModels(
            vector_override=vector_override,
            fail_query_substr=fail_query_substr,
        )


class _FakeQdrantClient:
    def __init__(
        self,
        *,
        corpus_points: list[tuple[str, str, int, int, float, str]] | None = None,
        override_model_on_first_hit: str | None = None,
        duplicate_first_chunk: bool = False,
        fail_on_call: int | None = None,
    ) -> None:
        self.query_calls: list[dict] = []
        self._corpus_points = corpus_points or []
        self._override_model_on_first_hit = override_model_on_first_hit
        self._duplicate_first_chunk = duplicate_first_chunk
        self._fail_on_call = fail_on_call

    def collection_exists(self, collection_name: str) -> bool:
        return collection_name == EXPECTED_COLLECTION_NAME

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
                "query_dim": len(query),
                "query_filter": query_filter,
                "limit": limit,
                "with_payload": with_payload,
            }
        )
        if self._fail_on_call is not None and len(self.query_calls) == self._fail_on_call:
            raise ConnectionError("Simulated Qdrant outage")

        points = []
        rows = list(self._corpus_points[:limit])
        if self._duplicate_first_chunk and rows:
            rows = [rows[0]] + rows
        for idx, (cid, did, page, cidx, score, title) in enumerate(rows[:limit]):
            model_name = (
                self._override_model_on_first_hit
                if idx == 0 and self._override_model_on_first_hit is not None
                else "gemini-embedding-001"
            )
            points.append(
                SimpleNamespace(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{did}:{cid}:{idx}")),
                    score=score,
                    payload={
                        "document_id": did,
                        "chunk_id": cid,
                        "chunk_index": cidx,
                        "page_number": page,
                        "title": title,
                        "section_name": "Section 1",
                        "embedding_model": model_name,
                        "metadata": {"original_filename": "paper.pdf"},
                    },
                )
            )
        return SimpleNamespace(points=points)


# ---------------------------------------------------------------------------
# Pure IR metric unit tests
# ---------------------------------------------------------------------------


def test_deduplication_preserves_first_seen_order() -> None:
    assert deduplicate_preserving_order(["c2", "c1", "c2", "", "c3", "c1"]) == ["c2", "c1", "c3"]

    hits = [_DummyHit("c1", "d1"), _DummyHit("c2", "d1"), _DummyHit("c1", "d1")]
    deduped, dups = deduplicate_hits_by_chunk_id(hits)
    assert [h.chunk_id for h in deduped] == ["c1", "c2"]
    assert dups == ["c1"]


def test_binary_relevance_threshold_and_grade_map() -> None:
    assert is_binary_relevant_question(3) is True
    assert is_binary_relevant_question(2) is True
    assert is_binary_relevant_question(1) is False
    assert is_binary_relevant_question(0) is False

    assert build_question_grade_map(["c1", "c2"], 3) == {"c1": 3, "c2": 3}
    assert build_question_grade_map(["c1", "c2"], 2) == {"c1": 2, "c2": 2}
    assert build_question_grade_map(["c1", "c2"], 1) == {}


def test_recall_precision_hit_rate_and_mrr() -> None:
    retrieved = ["x1", "c1", "x2", "c2", "x3"]
    relevant = {"c1", "c2", "c3"}

    assert recall_at_k(retrieved, relevant, 1) == pytest.approx(0.0)
    assert recall_at_k(retrieved, relevant, 3) == pytest.approx(1 / 3)
    assert recall_at_k(retrieved, relevant, 5) == pytest.approx(2 / 3)
    assert recall_at_k(retrieved, relevant, 10) == pytest.approx(2 / 3)

    # Standard Precision@K always divides by K even when fewer than K hits exist
    assert precision_at_k(retrieved, relevant, 1) == pytest.approx(0.0)
    assert precision_at_k(retrieved, relevant, 3) == pytest.approx(1 / 3)
    assert precision_at_k(retrieved, relevant, 5) == pytest.approx(2 / 5)
    assert precision_at_k(retrieved, relevant, 10) == pytest.approx(2 / 10)

    assert hit_rate_at_k(retrieved, relevant, 1) == 0.0
    assert hit_rate_at_k(retrieved, relevant, 3) == 1.0
    assert mrr_at_k(retrieved, relevant, 10) == pytest.approx(0.5)
    assert mrr_at_k(retrieved, relevant, 1) == 0.0


def test_ndcg_at_k_uniform_and_graded() -> None:
    # Single gold chunk at rank 1 -> nDCG = 1.0
    assert ndcg_at_k(["c1", "x1"], {"c1": 3}, k=10) == pytest.approx(1.0)
    # Single gold chunk at rank 2 -> (2^3 - 1)/log2(3) divided by (2^3 - 1)/log2(2) = 1/log2(3)
    expected_rank2 = 1.0 / math.log2(3)
    assert ndcg_at_k(["x1", "c1"], {"c1": 3}, k=10) == pytest.approx(expected_rank2)

    # Multi-chunk mixed-grade ranking tests exponential weighting properly
    grades = {"c_high": 3, "c_med": 2}
    ideal_dcg = (7.0 / math.log2(2)) + (3.0 / math.log2(3))
    actual_dcg = (3.0 / math.log2(2)) + (7.0 / math.log2(3))
    assert ndcg_at_k(["c_med", "c_high"], grades, k=10) == pytest.approx(actual_dcg / ideal_dcg)

    # When zero relevant items exist, nDCG is 0.0 safely
    assert ndcg_at_k(["x1"], {}, k=10) == 0.0


def test_evaluate_question_ranking_and_doc_recall() -> None:
    metrics = evaluate_question_ranking(
        retrieved_chunk_ids=["c_other", "c1", "c1", "c2"],
        retrieved_document_ids=["d_other", "d1", "d1", "d2"],
        relevant_chunk_ids=["c1", "c2"],
        relevant_document_ids=["d1", "d2"],
        question_relevance_grade=3,
    )
    assert metrics.recall_at_1 == 0.0
    assert metrics.recall_at_3 == 1.0
    assert metrics.precision_at_3 == pytest.approx(2 / 3)
    assert metrics.precision_at_10 == pytest.approx(2 / 10)
    assert metrics.mrr_at_10 == pytest.approx(0.5)
    assert metrics.doc_recall_at_1 == 0.0
    assert metrics.doc_recall_at_3 == 1.0

    # Question below binary threshold (< 2) gets 0.0
    excluded = evaluate_question_ranking(
        retrieved_chunk_ids=["c1"],
        retrieved_document_ids=["d1"],
        relevant_chunk_ids=["c1"],
        relevant_document_ids=["d1"],
        question_relevance_grade=1,
    )
    assert excluded.recall_at_1 == 0.0
    assert excluded.ndcg_at_10 == 0.0


def test_aggregate_and_latency_helpers() -> None:
    agg = aggregate_metric_rows(
        [{"recall_at_1": 1.0, "mrr_at_10": 1.0}, {"recall_at_1": 0.0, "mrr_at_10": 0.5}]
    )
    assert agg == {"recall_at_1": 0.5, "mrr_at_10": 0.75}

    lat = summarize_latencies_ms([10.0, 20.0, 30.0, 40.0])
    assert lat["count"] == 4.0
    assert lat["mean_ms"] == 25.0
    assert lat["min_ms"] == 10.0
    assert lat["p50_ms"] == 25.0
    assert lat["max_ms"] == 40.0


# ---------------------------------------------------------------------------
# Offline mocked runner tests against frozen benchmark_v1.json
# ---------------------------------------------------------------------------


def _build_mocked_services(
    *,
    genai_client: _FakeGenAIClient,
    qdrant_client: _FakeQdrantClient,
) -> tuple[Settings, EmbeddingService, QdrantVectorStore]:
    settings = Settings(
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        EMBEDDING_PROVIDER="gemini",
        EMBEDDING_MODEL="gemini-embedding-001",
        EMBEDDING_DIMENSION=384,
        GEMINI_API_KEY="test-fake-key",
        QDRANT_URL="https://fake-qdrant.example.com",
        QDRANT_API_KEY="fake-qdrant-key",
        QDRANT_COLLECTION_PREFIX="researchlens",
    )
    spec = get_embedding_model_spec("gemini-embedding-001")
    provider = GeminiEmbeddingProvider(
        spec,
        api_key="test-fake-key",
        output_dimensionality=384,
        client=genai_client,
    )
    emb_service = EmbeddingService(settings)
    emb_service.register_provider("gemini-embedding-001", provider)
    vector_store = QdrantVectorStore(settings, client=qdrant_client)
    return settings, emb_service, vector_store


def test_runner_rejects_modified_benchmark_hash(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    src_json = repo_root / "evaluation" / "datasets" / "benchmark_v1.json"
    tampered = json.loads(src_json.read_text(encoding="utf-8"))
    tampered["description"] = "TAMPERED"
    tampered_path = tmp_path / "tampered_benchmark.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")

    genai_client = _FakeGenAIClient()
    qdrant_client = _FakeQdrantClient()
    settings, emb_svc, vec_store = _build_mocked_services(
        genai_client=genai_client,
        qdrant_client=qdrant_client,
    )

    with pytest.raises(ValueError, match="Benchmark SHA-256 mismatch"):
        run_baseline_dense_evaluation(
            config=BaselineEvalConfig(
                benchmark_path=tampered_path,
                expected_sha256=FROZEN_BENCHMARK_SHA256,
            ),
            settings=settings,
            embedding_service=emb_svc,
            vector_store=vec_store,
        )
    assert genai_client.models.calls == []
    assert qdrant_client.query_calls == []


def test_runner_on_frozen_benchmark_with_mocked_gemini_and_qdrant(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    frozen_path = repo_root / "evaluation" / "datasets" / "benchmark_v1.json"
    benchmark_raw = json.loads(frozen_path.read_text(encoding="utf-8"))
    questions = benchmark_raw["questions"]

    # Build a synthetic 10-chunk corpus list using rl-001's chunks at ranks 1-2 + fillers
    rl001 = next(q for q in questions if q["question_id"] == "rl-001")
    corpus_points = [
        (rl001["relevant_chunk_ids"][0], rl001["relevant_document_ids"][0], 8, 0, 0.99, "Paper 1"),
        (rl001["relevant_chunk_ids"][1], rl001["relevant_document_ids"][0], 8, 1, 0.95, "Paper 1"),
    ]
    for idx in range(8):
        corpus_points.append((str(uuid.uuid4()), str(uuid.uuid4()), idx + 1, idx + 2, 0.5 - idx * 0.01, "Other"))

    genai_client = _FakeGenAIClient()
    qdrant_client = _FakeQdrantClient(corpus_points=corpus_points, duplicate_first_chunk=True)
    settings, emb_svc, vec_store = _build_mocked_services(
        genai_client=genai_client,
        qdrant_client=qdrant_client,
    )

    report = run_baseline_dense_evaluation(
        config=BaselineEvalConfig(benchmark_path=frozen_path, results_dir=tmp_path),
        settings=settings,
        embedding_service=emb_svc,
        vector_store=vec_store,
    )

    # Confirm 35 answerable executed, 5 unanswerable excluded, zero failures
    assert report["benchmark_sha256"] == FROZEN_BENCHMARK_SHA256
    assert report["summary"]["total_benchmark_questions"] == 40
    assert report["summary"]["answerable_evaluated_questions"] == 35
    assert report["summary"]["excluded_unanswerable_questions"] == 5
    assert report["summary"]["succeeded_questions"] == 35
    assert report["summary"]["failed_questions_count"] == 0
    assert report["errors"] == []

    # Verify embed_query received ONLY q.question and RETRIEVAL_QUERY 384d
    assert len(genai_client.models.calls) == 35
    answerable_qs = [q for q in questions if q["question_category"] != "unanswerable"]
    unanswerable_qs = [q for q in questions if q["question_category"] == "unanswerable"]

    for call, q in zip(genai_client.models.calls, answerable_qs):
        assert call["task_type"] == "RETRIEVAL_QUERY"
        assert call["output_dimensionality"] == 384
        assert call["contents"] == [" ".join(q["question"].split()).strip()]
        sent_text = call["contents"][0]
        assert q["expected_answer"] not in sent_text
        for excerpt in q["source_excerpts"]:
            if len(excerpt) > 15:
                assert excerpt not in sent_text

    # Unanswerable questions must never hit embed_query
    sent_all = {c["contents"][0] for c in genai_client.models.calls}
    for uq in unanswerable_qs:
        assert uq["question"] not in sent_all

    # Verify Qdrant queried target collection with NO document filter and limit=10
    assert len(qdrant_client.query_calls) == 35
    for qcall in qdrant_client.query_calls:
        assert qcall["collection_name"] == EXPECTED_COLLECTION_NAME
        assert qcall["query_dim"] == 384
        assert qcall["query_filter"] is None
        assert qcall["limit"] == 10

    # Verify deduplication on rl-001 removed duplicate chunk and scored 100% recall
    r001 = report["per_question_results"][0]
    assert r001["question_id"] == "rl-001"
    assert r001["raw_hit_count"] == 10
    assert r001["deduplicated_hit_count"] == 9
    assert r001["duplicate_chunk_ids"] == [rl001["relevant_chunk_ids"][0]]
    assert r001["missed_relevant_chunk_ids"] == []
    assert r001["metrics"]["recall_at_3"] == 1.0
    assert r001["metrics"]["ndcg_at_10"] == 1.0

    # Breakdown keys exist and write_baseline_reports produces valid JSON + Markdown
    assert set(report["breakdowns"]["by_scope"].keys()) == {"multi_document", "single_document"}
    assert report["breakdowns"]["by_scope"]["single_document"]["attempted"] == 30
    assert report["breakdowns"]["by_scope"]["multi_document"]["attempted"] == 5

    json_out, md_out = write_baseline_reports(report, results_dir=tmp_path, timestamp_slug="test")
    assert json_out.exists() and md_out.exists()
    assert FROZEN_BENCHMARK_SHA256 in md_out.read_text(encoding="utf-8")

    # Confirm frozen benchmark itself was never modified
    assert compute_sha256_upper(frozen_path) == FROZEN_BENCHMARK_SHA256


def test_runner_records_failures_explicitly_without_fabricating_zeros(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    frozen_path = repo_root / "evaluation" / "datasets" / "benchmark_v1.json"

    # Fail Qdrant on the 2nd question; verify 34 succeed and 1 is explicitly marked failed
    corpus_points = [(str(uuid.uuid4()), str(uuid.uuid4()), 1, 0, 0.9, "Paper 1")]
    genai_client = _FakeGenAIClient()
    qdrant_client = _FakeQdrantClient(corpus_points=corpus_points, fail_on_call=2)
    settings, emb_svc, vec_store = _build_mocked_services(
        genai_client=genai_client,
        qdrant_client=qdrant_client,
    )

    report = run_baseline_dense_evaluation(
        config=BaselineEvalConfig(benchmark_path=frozen_path, results_dir=tmp_path),
        settings=settings,
        embedding_service=emb_svc,
        vector_store=vec_store,
    )
    assert report["summary"]["succeeded_questions"] == 34
    assert report["summary"]["failed_questions_count"] == 1
    assert report["summary"]["errors_present"] is True
    assert len(report["errors"]) == 1
    assert report["errors"][0]["question_id"] == "rl-002"
    assert report["per_question_results"][1]["status"] == "failed"
    assert report["per_question_results"][1]["metrics"] is None


def test_runner_rejects_mismatched_hit_model_and_non_finite_vector(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    frozen_path = repo_root / "evaluation" / "datasets" / "benchmark_v1.json"

    # Non-finite vector from Gemini
    bad_vec_genai = _FakeGenAIClient(vector_override=[float("nan")] + [0.0] * 383)
    qdrant_ok = _FakeQdrantClient()
    settings, emb_svc, vec_store = _build_mocked_services(
        genai_client=bad_vec_genai,
        qdrant_client=qdrant_ok,
    )
    bad_vec_report = run_baseline_dense_evaluation(
        config=BaselineEvalConfig(benchmark_path=frozen_path, results_dir=tmp_path),
        settings=settings,
        embedding_service=emb_svc,
        vector_store=vec_store,
    )
    assert bad_vec_report["summary"]["succeeded_questions"] == 0
    assert bad_vec_report["summary"]["failed_questions_count"] == 35
    assert bad_vec_report["aggregate_metrics"] == {}

    # Mismatched embedding_model returned by Qdrant payload
    good_genai = _FakeGenAIClient()
    bad_hit_qdrant = _FakeQdrantClient(
        corpus_points=[(str(uuid.uuid4()), str(uuid.uuid4()), 1, 0, 0.9, "Paper 1")],
        override_model_on_first_hit="sentence-transformers/all-MiniLM-L6-v2",
    )
    settings2, emb_svc2, vec_store2 = _build_mocked_services(
        genai_client=good_genai,
        qdrant_client=bad_hit_qdrant,
    )
    bad_hit_report = run_baseline_dense_evaluation(
        config=BaselineEvalConfig(benchmark_path=frozen_path, results_dir=tmp_path),
        settings=settings2,
        embedding_service=emb_svc2,
        vector_store=vec_store2,
    )
    assert bad_hit_report["summary"]["failed_questions_count"] == 35
    assert "all-MiniLM-L6-v2" in bad_hit_report["errors"][0]["error_message"]
