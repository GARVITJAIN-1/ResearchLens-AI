"""Offline unit test verifying Phase 8.4 controlled RRF sweep runner logic."""

from __future__ import annotations

import json
from pathlib import Path

from app.core.config import Settings
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.models_registry import get_embedding_model_spec
from app.rag.vector_store import QdrantVectorStore
from evaluation.experiments.baseline_dense_eval import FROZEN_BENCHMARK_SHA256
from evaluation.experiments.phase84_hybrid_sweep import (
    DEFAULT_RRF_VARIANTS,
    format_sweep_markdown,
    run_controlled_rrf_sweep,
    write_phase84_reports,
)
from tests.test_bm25_and_hybrid_retriever import (
    _SpyGenAIClient,
    _SpyQdrantClient,
    _seed_frozen_benchmark_chunks,
    _sqlite_session,
)


def test_controlled_rrf_sweep_runs_six_variants_and_isolates_queries(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    frozen_path = repo_root / "evaluation" / "datasets" / "benchmark_v1.json"
    dense_ref = repo_root / "evaluation" / "results" / "baseline_dense_v1_20261217T160010Z.json"
    bm25_ref = repo_root / "evaluation" / "results" / "bm25_only_v1_20261217T162532Z.json"
    eq_hybrid_ref = repo_root / "evaluation" / "results" / "hybrid_rrf_v1_20261217T162532Z.json"

    bench_raw = json.loads(frozen_path.read_text(encoding="utf-8"))
    db = _sqlite_session()
    qdrant_points = _seed_frozen_benchmark_chunks(db, bench_raw["questions"])

    genai_client = _SpyGenAIClient()
    qdrant_client = _SpyQdrantClient(corpus_points=qdrant_points[:50])

    settings = Settings(
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        EMBEDDING_PROVIDER="gemini",
        EMBEDDING_MODEL="gemini-embedding-001",
        EMBEDDING_DIMENSION=384,
        GEMINI_API_KEY="fake-key",
        QDRANT_URL="https://fake-qdrant.example.com",
        QDRANT_API_KEY="fake-key",
        QDRANT_COLLECTION_PREFIX="researchlens",
    )
    spec = get_embedding_model_spec("gemini-embedding-001")
    provider = GeminiEmbeddingProvider(spec, api_key="fake-key", output_dimensionality=384, client=genai_client)
    emb_svc = EmbeddingService(settings)
    emb_svc.register_provider("gemini-embedding-001", provider)
    vec_store = QdrantVectorStore(settings, client=qdrant_client)

    payload = run_controlled_rrf_sweep(
        db=db,
        benchmark_path=frozen_path,
        expected_sha256=FROZEN_BENCHMARK_SHA256,
        dense_baseline_path=dense_ref,
        bm25_baseline_path=bm25_ref,
        equal_hybrid_path=eq_hybrid_ref,
        variants=DEFAULT_RRF_VARIANTS,
        settings=settings,
        embedding_service=emb_svc,
        vector_store=vec_store,
    )

    assert payload["benchmark_sha256"] == FROZEN_BENCHMARK_SHA256
    # 3 preserved baselines + 6 sweep variants
    assert len(payload["comparison_rows"]) == 9
    assert len(payload["variant_reports"]) == 6

    # Verify 35 Gemini query calls and 70 Qdrant calls (35 * {limit=25, limit=50}), document_ids=None
    assert len(genai_client.models.calls) == 35
    assert len(qdrant_client.query_calls) == 70
    assert {c["limit"] for c in qdrant_client.query_calls} == {25, 50}
    assert all(c["query_filter"] is None for c in qdrant_client.query_calls)

    md_text = format_sweep_markdown(payload)
    assert "Exploratory in-benchmark comparison" in md_text
    outputs = write_phase84_reports(payload, results_dir=tmp_path, timestamp_slug="mock")
    assert outputs["sweep_json"].exists() and outputs["sweep_md"].exists()
    db.close()
