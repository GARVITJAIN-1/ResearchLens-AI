"""Phase 8.3 evaluation runner for BM25-only and Dense+BM25 (RRF) retrieval vs. dense baseline."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

from sqlalchemy.orm import Session

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.core.config import Settings, get_settings
from app.database.session import SessionLocal, get_engine
from app.rag.bm25 import BM25Retriever, BM25SearchHit
from app.rag.embeddings import EmbeddingService
from app.rag.hybrid_retriever import HybridRetriever, HybridSearchHit
from app.rag.vector_store import QdrantVectorStore
from evaluation.datasets.schema import BenchmarkQuestion
from evaluation.experiments.baseline_dense_eval import (
    DEFAULT_BENCHMARK_PATH,
    DEFAULT_RESULTS_DIR,
    EXPECTED_COLLECTION_NAME,
    EXPECTED_DIMENSION,
    EXPECTED_MODEL_NAME,
    EXPECTED_PROVIDER,
    EXPECTED_TASK_TYPE,
    FROZEN_BENCHMARK_SHA256,
    TOP_K,
    BaselineEvalConfig,
    _build_group_breakdown,
    _format_metric_table_rows,
    _load_and_verify_benchmark,
)
from evaluation.metrics.retrieval_metrics import (
    DEFAULT_BINARY_RELEVANCE_THRESHOLD,
    aggregate_metric_rows,
    deduplicate_hits_by_chunk_id,
    evaluate_question_ranking,
    is_binary_relevant_question,
    summarize_latencies_ms,
)

DEFAULT_DENSE_BASELINE_REPORT_PATH = Path(
    "evaluation/results/baseline_dense_v1_20261217T160010Z.json"
)


@dataclass(frozen=True)
class BM25HybridEvalConfig:
    """Immutable configuration controlling BM25-only and Hybrid RRF benchmark runs."""

    benchmark_path: Path = DEFAULT_BENCHMARK_PATH
    expected_sha256: str | None = FROZEN_BENCHMARK_SHA256
    dense_baseline_path: Path = DEFAULT_DENSE_BASELINE_REPORT_PATH
    results_dir: Path = DEFAULT_RESULTS_DIR
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    rrf_k: int = 60
    candidate_k: int = 25
    top_k: int = TOP_K
    dense_weight: float = 1.0
    bm25_weight: float = 1.0
    binary_relevance_threshold: int = DEFAULT_BINARY_RELEVANCE_THRESHOLD
    require_frozen_v1_counts: bool = True


def load_preserved_dense_baseline(
    report_path: Path,
    *,
    expected_benchmark_sha256: str | None = FROZEN_BENCHMARK_SHA256,
) -> dict[str, Any]:
    """Load and validate the preserved Phase 8 dense baseline JSON report read-only."""
    if not report_path.exists():
        raise FileNotFoundError(
            f"Preserved dense baseline report not found: {report_path}"
        )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if (
        expected_benchmark_sha256 is not None
        and report.get("benchmark_sha256") != expected_benchmark_sha256.strip().upper()
    ):
        raise ValueError(
            f"Dense baseline report '{report_path}' benchmark_sha256 "
            f"'{report.get('benchmark_sha256')}' does not match expected '{expected_benchmark_sha256}'."
        )
    return report


def _score_retrieved_hits(
    *,
    question: BenchmarkQuestion,
    mode: str,
    hits: list[BM25SearchHit] | list[HybridSearchHit],
    raw_hit_count: int,
    duplicate_chunk_ids: list[str],
    timings_ms: dict[str, float],
    binary_threshold: int,
) -> dict[str, Any]:
    scope = "multi_document" if len(set(question.relevant_document_ids)) >= 2 else "single_document"
    relevant_chunk_ids = [str(cid) for cid in question.relevant_chunk_ids]
    relevant_document_ids = [str(did) for did in question.relevant_document_ids]

    retrieved_chunk_ids = [str(h.chunk_id) for h in hits]
    retrieved_doc_ids = [str(h.document_id) for h in hits]

    metrics = evaluate_question_ranking(
        retrieved_chunk_ids=retrieved_chunk_ids,
        retrieved_document_ids=retrieved_doc_ids,
        relevant_chunk_ids=relevant_chunk_ids,
        relevant_document_ids=relevant_document_ids,
        question_relevance_grade=int(question.relevance_grade),
        binary_threshold=binary_threshold,
        deduplicate=False,
    )

    binary_rel = is_binary_relevant_question(
        int(question.relevance_grade),
        threshold=binary_threshold,
    )
    rel_chunk_set = set(relevant_chunk_ids) if binary_rel else set()
    rel_doc_set = set(relevant_document_ids) if binary_rel else set()
    retrieved_chunk_set = set(retrieved_chunk_ids)
    missed_chunk_ids = [cid for cid in relevant_chunk_ids if cid not in retrieved_chunk_set]

    ranked_payload: list[dict[str, Any]] = []
    for rank, hit in enumerate(hits, start=1):
        entry: dict[str, Any] = {
            "rank": rank,
            "chunk_id": str(hit.chunk_id),
            "document_id": str(hit.document_id),
            "page_number": int(hit.page_number),
            "chunk_index": int(hit.chunk_index),
            "title": hit.title,
            "section_name": hit.section_name,
            "is_relevant": str(hit.chunk_id) in rel_chunk_set,
            "is_relevant_document": str(hit.document_id) in rel_doc_set,
        }
        if isinstance(hit, HybridSearchHit):
            entry.update(
                {
                    "rrf_score": round(float(hit.rrf_score), 8),
                    "dense_score": round(float(hit.dense_score), 6)
                    if hit.dense_score is not None
                    else None,
                    "dense_rank": hit.dense_rank,
                    "bm25_score": round(float(hit.bm25_score), 6)
                    if hit.bm25_score is not None
                    else None,
                    "bm25_rank": hit.bm25_rank,
                    "retrieval_sources": list(hit.retrieval_sources),
                }
            )
        else:
            entry["bm25_score"] = round(float(hit.score), 6)
        ranked_payload.append(entry)

    return {
        "question_id": question.question_id,
        "question": question.question,
        "question_category": str(question.question_category),
        "difficulty": str(question.difficulty),
        "scope": scope,
        "retrieval_mode": mode,
        "relevance_grade": int(question.relevance_grade),
        "relevant_document_ids": relevant_document_ids,
        "relevant_chunk_ids": relevant_chunk_ids,
        "relevant_page_numbers": list(question.relevant_page_numbers),
        "status": "succeeded",
        "error_type": None,
        "error_message": None,
        "latencies_ms": timings_ms,
        "total_latency_ms": round(timings_ms["total_ms"], 3),
        "raw_hit_count": raw_hit_count,
        "deduplicated_hit_count": len(hits),
        "duplicate_chunk_ids": duplicate_chunk_ids,
        "retrieved_hits": ranked_payload,
        "missed_relevant_chunk_ids": missed_chunk_ids,
        "metrics": metrics.to_dict(),
    }


def _failed_question_record(
    *,
    question: BenchmarkQuestion,
    mode: str,
    exc: Exception,
) -> dict[str, Any]:
    scope = "multi_document" if len(set(question.relevant_document_ids)) >= 2 else "single_document"
    relevant_chunk_ids = [str(cid) for cid in question.relevant_chunk_ids]
    relevant_document_ids = [str(did) for did in question.relevant_document_ids]
    return {
        "question_id": question.question_id,
        "question": question.question,
        "question_category": str(question.question_category),
        "difficulty": str(question.difficulty),
        "scope": scope,
        "retrieval_mode": mode,
        "relevance_grade": int(question.relevance_grade),
        "relevant_document_ids": relevant_document_ids,
        "relevant_chunk_ids": relevant_chunk_ids,
        "relevant_page_numbers": list(question.relevant_page_numbers),
        "status": "failed",
        "error_type": type(exc).__name__,
        "error_message": str(exc),
        "latencies_ms": {},
        "total_latency_ms": None,
        "raw_hit_count": 0,
        "deduplicated_hit_count": 0,
        "duplicate_chunk_ids": [],
        "retrieved_hits": [],
        "missed_relevant_chunk_ids": list(relevant_chunk_ids),
        "metrics": None,
    }


def _build_experiment_report(
    *,
    experiment_name: str,
    mode: str,
    dataset_name: str,
    dataset_version: str,
    benchmark_path: Path,
    benchmark_sha256: str,
    total_questions: int,
    answerable_count: int,
    excluded_unanswerable_ids: list[str],
    started_utc: datetime,
    completed_utc: datetime,
    retrieval_configuration: dict[str, Any],
    per_question_results: list[dict[str, Any]],
) -> dict[str, Any]:
    succeeded_rows = [r for r in per_question_results if r["status"] == "succeeded"]
    failed_rows = [
        {
            "question_id": r["question_id"],
            "question_category": r["question_category"],
            "error_type": r["error_type"],
            "error_message": r["error_message"],
        }
        for r in per_question_results
        if r["status"] != "succeeded"
    ]

    latency_keys: set[str] = set()
    for row in succeeded_rows:
        latency_keys.update(row["latencies_ms"].keys())

    latency_summary = {
        key: summarize_latencies_ms(
            [float(row["latencies_ms"][key]) for row in succeeded_rows if key in row["latencies_ms"]]
        )
        for key in sorted(latency_keys)
    }

    return {
        "experiment_name": experiment_name,
        "retrieval_mode": mode,
        "dataset_name": dataset_name,
        "dataset_version": dataset_version,
        "benchmark_path": str(benchmark_path.as_posix()),
        "benchmark_sha256": benchmark_sha256,
        "started_at_utc": started_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "completed_at_utc": completed_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "retrieval_configuration": retrieval_configuration,
        "summary": {
            "total_benchmark_questions": total_questions,
            "answerable_evaluated_questions": answerable_count,
            "excluded_unanswerable_questions": len(excluded_unanswerable_ids),
            "excluded_unanswerable_ids": excluded_unanswerable_ids,
            "succeeded_questions": len(succeeded_rows),
            "failed_questions_count": len(failed_rows),
            "errors_present": len(failed_rows) > 0,
        },
        "aggregate_metrics": aggregate_metric_rows([r["metrics"] for r in succeeded_rows]),
        "breakdowns": {
            "by_category": _build_group_breakdown(per_question_results, key_field="question_category"),
            "by_difficulty": _build_group_breakdown(per_question_results, key_field="difficulty"),
            "by_scope": _build_group_breakdown(per_question_results, key_field="scope"),
            "by_relevance_grade": _build_group_breakdown(per_question_results, key_field="relevance_grade"),
        },
        "latency_ms": latency_summary,
        "errors": failed_rows,
        "per_question_results": per_question_results,
    }


def run_bm25_only_evaluation(
    *,
    db: Session,
    config: BM25HybridEvalConfig | None = None,
    settings: Settings | None = None,
    bm25_retriever: BM25Retriever | None = None,
) -> dict[str, Any]:
    """Run unrestricted BM25-only retrieval over COMPLETED Neon chunks for all 35 queries."""
    resolved_config = config or BM25HybridEvalConfig()
    resolved_settings = settings or get_settings()
    resolved_bm25 = bm25_retriever or BM25Retriever(
        resolved_settings,
        k1=resolved_config.bm25_k1,
        b=resolved_config.bm25_b,
    )

    dataset, benchmark_sha256, answerable_questions, excluded_ids = _load_and_verify_benchmark(
        BaselineEvalConfig(
            benchmark_path=resolved_config.benchmark_path,
            expected_sha256=resolved_config.expected_sha256,
            require_frozen_v1_counts=resolved_config.require_frozen_v1_counts,
        )
    )

    # Warm the index once and track cold index build time separately from per-query scoring.
    t_warm = time.perf_counter()
    corpus_index = resolved_bm25.get_index(db)
    index_build_ms = round((time.perf_counter() - t_warm) * 1000.0, 3)

    started_utc = datetime.now(timezone.utc)
    per_question_results: list[dict[str, Any]] = []
    for question in answerable_questions:
        try:
            t0 = time.perf_counter()
            raw_hits = resolved_bm25.search(
                db=db,
                query=question.question,
                document_ids=None,
                limit=resolved_config.top_k,
            )
            bm25_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            deduped, dups = deduplicate_hits_by_chunk_id(raw_hits)
            per_question_results.append(
                _score_retrieved_hits(
                    question=question,
                    mode="bm25_only",
                    hits=deduped,
                    raw_hit_count=len(raw_hits),
                    duplicate_chunk_ids=dups,
                    timings_ms={"bm25_search_ms": bm25_ms, "total_ms": bm25_ms},
                    binary_threshold=resolved_config.binary_relevance_threshold,
                )
            )
        except Exception as exc:
            per_question_results.append(
                _failed_question_record(question=question, mode="bm25_only", exc=exc)
            )
    completed_utc = datetime.now(timezone.utc)

    return _build_experiment_report(
        experiment_name="phase8_3_bm25_only_retrieval",
        mode="bm25_only",
        dataset_name=dataset.dataset_name,
        dataset_version=dataset.dataset_version,
        benchmark_path=resolved_config.benchmark_path,
        benchmark_sha256=benchmark_sha256,
        total_questions=len(dataset.questions),
        answerable_count=len(answerable_questions),
        excluded_unanswerable_ids=excluded_ids,
        started_utc=started_utc,
        completed_utc=completed_utc,
        retrieval_configuration={
            "retriever": "okapi_bm25_in_memory",
            "bm25_k1": resolved_config.bm25_k1,
            "bm25_b": resolved_config.bm25_b,
            "idf_formula": "positive_rsj_log((N - df + 0.5)/(df + 0.5) + 1.0)",
            "corpus_chunks_indexed": corpus_index.corpus_size,
            "index_build_latency_ms": index_build_ms,
            "search_limit": resolved_config.top_k,
            "document_ids_filter": None,
            "query_input_policy": "question_only",
            "binary_relevance_threshold": resolved_config.binary_relevance_threshold,
        },
        per_question_results=per_question_results,
    )


def run_hybrid_rrf_evaluation(
    *,
    db: Session,
    config: BM25HybridEvalConfig | None = None,
    settings: Settings | None = None,
    embedding_service: EmbeddingService | None = None,
    vector_store: QdrantVectorStore | None = None,
    bm25_retriever: BM25Retriever | None = None,
) -> dict[str, Any]:
    """Run unrestricted Dense + BM25 (RRF) retrieval for all 35 answerable queries."""
    resolved_config = config or BM25HybridEvalConfig()
    resolved_settings = settings or get_settings()
    resolved_emb = embedding_service or EmbeddingService(resolved_settings)
    resolved_vs = vector_store or QdrantVectorStore(resolved_settings)
    resolved_bm25 = bm25_retriever or BM25Retriever(
        resolved_settings,
        k1=resolved_config.bm25_k1,
        b=resolved_config.bm25_b,
    )

    hybrid_retriever = HybridRetriever(
        settings=resolved_settings,
        embedding_service=resolved_emb,
        vector_store=resolved_vs,
        bm25_retriever=resolved_bm25,
        db=db,
    )

    dataset, benchmark_sha256, answerable_questions, excluded_ids = _load_and_verify_benchmark(
        BaselineEvalConfig(
            benchmark_path=resolved_config.benchmark_path,
            expected_sha256=resolved_config.expected_sha256,
            require_frozen_v1_counts=resolved_config.require_frozen_v1_counts,
        )
    )

    t_warm = time.perf_counter()
    corpus_index = resolved_bm25.get_index(db)
    bm25_warm_ms = round((time.perf_counter() - t_warm) * 1000.0, 3)

    started_utc = datetime.now(timezone.utc)
    per_question_results: list[dict[str, Any]] = []
    for question in answerable_questions:
        try:
            t_total = time.perf_counter()
            res = hybrid_retriever.retrieve_detailed(
                question.question,
                db=db,
                document_ids=None,
                top_k=resolved_config.top_k,
                candidate_k=resolved_config.candidate_k,
                k_rrf=resolved_config.rrf_k,
                dense_weight=resolved_config.dense_weight,
                bm25_weight=resolved_config.bm25_weight,
            )
            total_ms = round((time.perf_counter() - t_total) * 1000.0, 3)
            per_question_results.append(
                _score_retrieved_hits(
                    question=question,
                    mode="hybrid_rrf",
                    hits=res.hits,
                    raw_hit_count=len(res.hits),
                    duplicate_chunk_ids=[],
                    timings_ms={
                        "embed_query_ms": res.embed_latency_ms,
                        "dense_search_ms": res.dense_search_latency_ms,
                        "bm25_search_ms": res.bm25_search_latency_ms,
                        "fusion_ms": res.fusion_latency_ms,
                        "total_ms": total_ms,
                    },
                    binary_threshold=resolved_config.binary_relevance_threshold,
                )
            )
        except Exception as exc:
            per_question_results.append(
                _failed_question_record(question=question, mode="hybrid_rrf", exc=exc)
            )
    completed_utc = datetime.now(timezone.utc)

    return _build_experiment_report(
        experiment_name="phase8_3_hybrid_dense_bm25_rrf_retrieval",
        mode="hybrid_rrf",
        dataset_name=dataset.dataset_name,
        dataset_version=dataset.dataset_version,
        benchmark_path=resolved_config.benchmark_path,
        benchmark_sha256=benchmark_sha256,
        total_questions=len(dataset.questions),
        answerable_count=len(answerable_questions),
        excluded_unanswerable_ids=excluded_ids,
        started_utc=started_utc,
        completed_utc=completed_utc,
        retrieval_configuration={
            "provider": EXPECTED_PROVIDER,
            "model": resolved_settings.resolved_embedding_model,
            "task_type": EXPECTED_TASK_TYPE,
            "dimension": EXPECTED_DIMENSION,
            "collection_name": resolved_vs.collection_name_for_model(
                resolved_settings.resolved_embedding_model
            ),
            "bm25_k1": resolved_config.bm25_k1,
            "bm25_b": resolved_config.bm25_b,
            "corpus_chunks_indexed": corpus_index.corpus_size,
            "bm25_index_build_latency_ms": bm25_warm_ms,
            "candidate_k_per_modality": resolved_config.candidate_k,
            "rrf_k": resolved_config.rrf_k,
            "dense_weight": resolved_config.dense_weight,
            "bm25_weight": resolved_config.bm25_weight,
            "search_limit": resolved_config.top_k,
            "document_ids_filter": None,
            "query_input_policy": "question_only",
            "binary_relevance_threshold": resolved_config.binary_relevance_threshold,
        },
        per_question_results=per_question_results,
    )


def build_three_way_comparison(
    *,
    dense_baseline_report: dict[str, Any],
    bm25_report: dict[str, Any],
    hybrid_report: dict[str, Any],
) -> dict[str, Any]:
    """Compare preserved dense baseline, BM25-only, and Dense+BM25 RRF cleanly."""
    dense_agg = dense_baseline_report.get("aggregate_metrics") or {}
    bm25_agg = bm25_report.get("aggregate_metrics") or {}
    hybrid_agg = hybrid_report.get("aggregate_metrics") or {}

    metric_keys = [
        "recall_at_1",
        "recall_at_3",
        "recall_at_5",
        "recall_at_10",
        "precision_at_1",
        "precision_at_3",
        "precision_at_5",
        "precision_at_10",
        "mrr_at_10",
        "ndcg_at_10",
        "hit_rate_at_10",
        "doc_recall_at_10",
    ]
    comparison_table: dict[str, dict[str, float | None]] = {}
    for key in metric_keys:
        d_val = dense_agg.get(key)
        b_val = bm25_agg.get(key)
        h_val = hybrid_agg.get(key)
        comparison_table[key] = {
            "dense_baseline": d_val,
            "bm25_only": b_val,
            "hybrid_rrf": h_val,
            "hybrid_minus_dense": round(h_val - d_val, 6)
            if h_val is not None and d_val is not None
            else None,
            "bm25_minus_dense": round(b_val - d_val, 6)
            if b_val is not None and d_val is not None
            else None,
        }

    # Check recovery on questions where dense baseline scored zero HitRate@10
    dense_zero_ids = [
        row["question_id"]
        for row in dense_baseline_report.get("per_question_results", [])
        if (row.get("metrics") or {}).get("recall_at_10", 0.0) == 0.0
    ]
    bm25_by_id = {r["question_id"]: r for r in bm25_report.get("per_question_results", [])}
    hybrid_by_id = {r["question_id"]: r for r in hybrid_report.get("per_question_results", [])}

    zero_hit_recovery = []
    for qid in dense_zero_ids:
        b_row = bm25_by_id.get(qid, {})
        h_row = hybrid_by_id.get(qid, {})
        zero_hit_recovery.append(
            {
                "question_id": qid,
                "dense_recall_at_10": 0.0,
                "bm25_recall_at_10": (b_row.get("metrics") or {}).get("recall_at_10"),
                "bm25_mrr_at_10": (b_row.get("metrics") or {}).get("mrr_at_10"),
                "hybrid_recall_at_10": (h_row.get("metrics") or {}).get("recall_at_10"),
                "hybrid_mrr_at_10": (h_row.get("metrics") or {}).get("mrr_at_10"),
            }
        )

    return {
        "benchmark_sha256": hybrid_report["benchmark_sha256"],
        "dense_baseline_report_started_at_utc": dense_baseline_report.get("started_at_utc"),
        "metrics_comparison": comparison_table,
        "zero_hit_recovery": zero_hit_recovery,
        "category_comparison": {
            cat: {
                "dense_recall_at_10": (
                    (dense_baseline_report.get("breakdowns", {}).get("by_category", {}).get(cat, {}).get("metrics") or {}).get("recall_at_10")
                ),
                "bm25_recall_at_10": (
                    (bm25_report.get("breakdowns", {}).get("by_category", {}).get(cat, {}).get("metrics") or {}).get("recall_at_10")
                ),
                "hybrid_recall_at_10": (
                    (hybrid_report.get("breakdowns", {}).get("by_category", {}).get(cat, {}).get("metrics") or {}).get("recall_at_10")
                ),
                "dense_mrr_at_10": (
                    (dense_baseline_report.get("breakdowns", {}).get("by_category", {}).get(cat, {}).get("metrics") or {}).get("mrr_at_10")
                ),
                "bm25_mrr_at_10": (
                    (bm25_report.get("breakdowns", {}).get("by_category", {}).get(cat, {}).get("metrics") or {}).get("mrr_at_10")
                ),
                "hybrid_mrr_at_10": (
                    (hybrid_report.get("breakdowns", {}).get("by_category", {}).get(cat, {}).get("metrics") or {}).get("mrr_at_10")
                ),
            }
            for cat in sorted((hybrid_report.get("breakdowns", {}).get("by_category", {})).keys())
        },
    }


def format_experiment_markdown(report: dict[str, Any]) -> str:
    """Format a standalone Markdown report for BM25-only or Hybrid RRF runs."""
    cfg = report["retrieval_configuration"]
    summary = report["summary"]
    agg = report["aggregate_metrics"]
    lat = report["latency_ms"]

    lines = [
        f"# ResearchLens AI — Phase 8.3 Evaluation Report (`{report['retrieval_mode']}`)",
        "",
        f"- **Dataset:** `{report['dataset_name']}` (`v{report['dataset_version']}`)",
        f"- **Benchmark SHA-256:** `{report['benchmark_sha256']}`",
        f"- **Run Window (UTC):** `{report['started_at_utc']}` -> `{report['completed_at_utc']}`",
        f"- **Coverage:** `{summary['succeeded_questions']}/{summary['answerable_evaluated_questions']}` succeeded (`{summary['failed_questions_count']}` failed; `{summary['excluded_unanswerable_questions']}` unanswerable excluded)",
        "",
        "## Aggregate Macro Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        *_format_metric_table_rows(agg),
        "",
        "## Configuration",
        "",
        "```json",
        json.dumps(cfg, indent=2),
        "```",
        "",
        "## Latency Summary (ms)",
        "",
        "| Stage | Count | Mean | Min | P50 | P95 | Max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for stage_key, stats in lat.items():
        lines.append(
            f"| `{stage_key}` | {int(stats['count'])} | {stats['mean_ms']:.2f} | "
            f"{stats['min_ms']:.2f} | {stats['p50_ms']:.2f} | {stats['p95_ms']:.2f} | {stats['max_ms']:.2f} |"
        )

    for section_key, title in [
        ("by_category", "Breakdown by Category"),
        ("by_difficulty", "Breakdown by Difficulty"),
        ("by_scope", "Breakdown by Scope"),
    ]:
        lines.extend(
            [
                "",
                f"## {title}",
                "",
                "| Group | Succeeded / Attempted | Recall@1 | Recall@5 | Recall@10 | Precision@5 | MRR@10 | nDCG@10 |",
                "| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for name, payload in report["breakdowns"][section_key].items():
            m = payload["metrics"]
            if m:
                lines.append(
                    f"| `{name}` | {payload['succeeded']}/{payload['attempted']} | "
                    f"{m['recall_at_1']:.4f} | {m['recall_at_5']:.4f} | {m['recall_at_10']:.4f} | "
                    f"{m['precision_at_5']:.4f} | {m['mrr_at_10']:.4f} | {m['ndcg_at_10']:.4f} |"
                )
            else:
                lines.append(f"| `{name}` | {payload['succeeded']}/{payload['attempted']} | - | - | - | - | - | - |")

    return "\n".join(lines) + "\n"


def format_comparison_markdown(comparison: dict[str, Any]) -> str:
    """Format side-by-side Dense vs. BM25-only vs. Hybrid RRF Markdown table."""
    lines = [
        "# ResearchLens AI — Phase 8.3 Three-Way Retrieval Comparison",
        "",
        f"- **Benchmark SHA-256:** `{comparison['benchmark_sha256']}`",
        f"- **Preserved Dense Baseline Timestamp:** `{comparison['dense_baseline_report_started_at_utc']}`",
        "",
        "## Overall Metrics",
        "",
        "| Metric | Dense Baseline | BM25-Only | Dense + BM25 (RRF) | Delta (Hybrid - Dense) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for key, vals in comparison["metrics_comparison"].items():
        d = f"{vals['dense_baseline']:.4f}" if vals["dense_baseline"] is not None else "-"
        b = f"{vals['bm25_only']:.4f}" if vals["bm25_only"] is not None else "-"
        h = f"{vals['hybrid_rrf']:.4f}" if vals["hybrid_rrf"] is not None else "-"
        delta = (
            f"{vals['hybrid_minus_dense']:+.4f}" if vals["hybrid_minus_dense"] is not None else "-"
        )
        lines.append(f"| `{key}` | {d} | {b} | {h} | {delta} |")

    if comparison["zero_hit_recovery"]:
        lines.extend(
            [
                "",
                "## Dense Zero-Hit Question Recovery",
                "",
                "| Question | Dense R@10 | BM25 R@10 | BM25 MRR@10 | Hybrid R@10 | Hybrid MRR@10 |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in comparison["zero_hit_recovery"]:
            br = f"{row['bm25_recall_at_10']:.4f}" if row["bm25_recall_at_10"] is not None else "-"
            bm = f"{row['bm25_mrr_at_10']:.4f}" if row["bm25_mrr_at_10"] is not None else "-"
            hr = f"{row['hybrid_recall_at_10']:.4f}" if row["hybrid_recall_at_10"] is not None else "-"
            hm = f"{row['hybrid_mrr_at_10']:.4f}" if row["hybrid_mrr_at_10"] is not None else "-"
            lines.append(f"| `{row['question_id']}` | `0.0000` | {br} | {bm} | {hr} | {hm} |")

    return "\n".join(lines) + "\n"


def write_phase83_reports(
    *,
    bm25_report: dict[str, Any],
    hybrid_report: dict[str, Any],
    comparison: dict[str, Any],
    results_dir: Path = DEFAULT_RESULTS_DIR,
    timestamp_slug: str | None = None,
) -> dict[str, Path]:
    """Persist timestamped JSON and Markdown artifacts for BM25, Hybrid RRF, and comparison."""
    results_dir.mkdir(parents=True, exist_ok=True)
    slug = timestamp_slug or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    bm25_json = results_dir / f"bm25_only_v1_{slug}.json"
    bm25_md = results_dir / f"bm25_only_v1_{slug}.md"
    hybrid_json = results_dir / f"hybrid_rrf_v1_{slug}.json"
    hybrid_md = results_dir / f"hybrid_rrf_v1_{slug}.md"
    comp_json = results_dir / f"retrieval_comparison_v1_{slug}.json"
    comp_md = results_dir / f"retrieval_comparison_v1_{slug}.md"

    bm25_json.write_text(json.dumps(bm25_report, indent=2) + "\n", encoding="utf-8")
    bm25_md.write_text(format_experiment_markdown(bm25_report), encoding="utf-8")
    hybrid_json.write_text(json.dumps(hybrid_report, indent=2) + "\n", encoding="utf-8")
    hybrid_md.write_text(format_experiment_markdown(hybrid_report), encoding="utf-8")
    comp_json.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
    comp_md.write_text(format_comparison_markdown(comparison), encoding="utf-8")

    return {
        "bm25_json": bm25_json,
        "bm25_md": bm25_md,
        "hybrid_json": hybrid_json,
        "hybrid_md": hybrid_md,
        "comparison_json": comp_json,
        "comparison_md": comp_md,
    }


def main() -> int:
    """CLI entrypoint to run BM25-only + Hybrid RRF evaluations against Neon & Qdrant."""
    parser = argparse.ArgumentParser(
        description="Run ResearchLens AI Phase 8.3 BM25-only and Dense+BM25 (RRF) evaluation."
    )
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCHMARK_PATH)
    parser.add_argument("--dense-baseline", type=Path, default=DEFAULT_DENSE_BASELINE_REPORT_PATH)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--expected-sha256", type=str, default=FROZEN_BENCHMARK_SHA256)
    args = parser.parse_args()

    config = BM25HybridEvalConfig(
        benchmark_path=args.benchmark,
        expected_sha256=args.expected_sha256,
        dense_baseline_path=args.dense_baseline,
        results_dir=args.results_dir,
    )
    dense_baseline = load_preserved_dense_baseline(
        config.dense_baseline_path,
        expected_benchmark_sha256=config.expected_sha256,
    )

    get_engine()
    with SessionLocal() as db:
        bm25_report = run_bm25_only_evaluation(db=db, config=config)
        hybrid_report = run_hybrid_rrf_evaluation(db=db, config=config)

    comparison = build_three_way_comparison(
        dense_baseline_report=dense_baseline,
        bm25_report=bm25_report,
        hybrid_report=hybrid_report,
    )
    paths = write_phase83_reports(
        bm25_report=bm25_report,
        hybrid_report=hybrid_report,
        comparison=comparison,
        results_dir=config.results_dir,
    )
    for key, path in paths.items():
        print(f"{key}: {path}")
    if bm25_report["errors"] or hybrid_report["errors"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
