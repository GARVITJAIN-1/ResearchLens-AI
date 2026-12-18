"""Phase 8 baseline dense retrieval evaluator using Gemini + Qdrant Cloud."""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.core.config import Settings, get_settings
from app.rag.embeddings import EmbeddingProviderProtocol, EmbeddingService
from app.rag.vector_store import QdrantVectorStore, VectorSearchHit
from evaluation.datasets.manager import BenchmarkDatasetManager
from evaluation.datasets.schema import (
    BenchmarkDataset,
    BenchmarkQuestion,
    QuestionCategory,
    ReviewStatus,
)
from evaluation.metrics.retrieval_metrics import (
    DEFAULT_BINARY_RELEVANCE_THRESHOLD,
    aggregate_metric_rows,
    deduplicate_hits_by_chunk_id,
    evaluate_question_ranking,
    is_binary_relevant_question,
    summarize_latencies_ms,
)

DEFAULT_BENCHMARK_PATH = Path("evaluation/datasets/benchmark_v1.json")
DEFAULT_RESULTS_DIR = Path("evaluation/results")
FROZEN_BENCHMARK_SHA256 = "E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7"
EXPECTED_PROVIDER = "gemini"
EXPECTED_MODEL_NAME = "gemini-embedding-001"
EXPECTED_TASK_TYPE = "RETRIEVAL_QUERY"
EXPECTED_DIMENSION = 384
EXPECTED_COLLECTION_NAME = "researchlens_gemini_embedding_001_384"
TOP_K = 10


@dataclass(frozen=True)
class BaselineEvalConfig:
    """Immutable configuration controlling the baseline dense retrieval evaluation run."""

    benchmark_path: Path = DEFAULT_BENCHMARK_PATH
    expected_sha256: str | None = FROZEN_BENCHMARK_SHA256
    results_dir: Path = DEFAULT_RESULTS_DIR
    model_name: str = EXPECTED_MODEL_NAME
    expected_provider: str = EXPECTED_PROVIDER
    expected_dimension: int = EXPECTED_DIMENSION
    expected_collection_name: str | None = EXPECTED_COLLECTION_NAME
    top_k: int = TOP_K
    binary_relevance_threshold: int = DEFAULT_BINARY_RELEVANCE_THRESHOLD
    require_frozen_v1_counts: bool = True


def compute_sha256_upper(path: Path) -> str:
    """Calculate uppercase hex SHA-256 checksum for a file without modifying it."""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def _load_and_verify_benchmark(
    config: BaselineEvalConfig,
) -> tuple[BenchmarkDataset, str, list[BenchmarkQuestion], list[str]]:
    """Verify benchmark hash, load read-only dataset, and partition answerable queries."""
    if not config.benchmark_path.exists():
        raise FileNotFoundError(f"Benchmark file not found: {config.benchmark_path}")

    actual_sha256 = compute_sha256_upper(config.benchmark_path)
    if config.expected_sha256 is not None:
        expected = config.expected_sha256.strip().upper()
        if actual_sha256 != expected:
            raise ValueError(
                f"Benchmark SHA-256 mismatch for '{config.benchmark_path}': "
                f"expected {expected}, got {actual_sha256}."
            )

    dataset = BenchmarkDatasetManager().load(config.benchmark_path)
    unapproved = [
        q.question_id for q in dataset.questions if q.review_status != ReviewStatus.APPROVED
    ]
    if unapproved:
        raise ValueError(
            f"Benchmark contains non-APPROVED questions: {unapproved}."
        )

    answerable: list[BenchmarkQuestion] = []
    excluded_unanswerable_ids: list[str] = []
    for question in dataset.questions:
        if question.question_category == QuestionCategory.UNANSWERABLE:
            excluded_unanswerable_ids.append(question.question_id)
        else:
            answerable.append(question)

    if config.require_frozen_v1_counts:
        if len(dataset.questions) != 40 or len(answerable) != 35 or len(excluded_unanswerable_ids) != 5:
            raise ValueError(
                "Frozen Benchmark v1 must contain 40 questions (35 answerable, 5 unanswerable); "
                f"got total={len(dataset.questions)}, answerable={len(answerable)}, "
                f"unanswerable={len(excluded_unanswerable_ids)}."
            )

    return dataset, actual_sha256, answerable, excluded_unanswerable_ids


def _validate_runtime_configuration(
    *,
    config: BaselineEvalConfig,
    provider: EmbeddingProviderProtocol,
    vector_store: QdrantVectorStore,
) -> str:
    """Ensure active provider and Qdrant collection match intended baseline parameters."""
    spec = provider.spec
    if spec.provider != config.expected_provider:
        raise ValueError(
            f"Expected embedding provider '{config.expected_provider}', got '{spec.provider}'."
        )
    if spec.model_name != config.model_name:
        raise ValueError(
            f"Expected embedding model '{config.model_name}', got '{spec.model_name}'."
        )
    if spec.dimension != config.expected_dimension:
        raise ValueError(
            f"Expected embedding dimension {config.expected_dimension}, got {spec.dimension}."
        )

    collection_name = vector_store.collection_name_for_model(spec.model_name)
    if (
        config.expected_collection_name is not None
        and collection_name != config.expected_collection_name
    ):
        raise ValueError(
            f"Expected Qdrant collection '{config.expected_collection_name}', got '{collection_name}'."
        )
    return collection_name


def _validate_query_vector(query_vector: list[float], expected_dimension: int) -> None:
    """Verify embedded query vector dimension and finiteness."""
    if len(query_vector) != expected_dimension:
        raise ValueError(
            f"Query embedding dimension mismatch: expected {expected_dimension}, got {len(query_vector)}."
        )
    if not all(isinstance(v, (int, float)) and math.isfinite(float(v)) for v in query_vector):
        raise ValueError("Query embedding contains non-finite values.")


def _validate_search_hits(
    hits: list[VectorSearchHit],
    *,
    expected_model_name: str,
) -> None:
    """Verify every Qdrant hit carries valid IDs and matches the expected model payload."""
    for idx, hit in enumerate(hits, start=1):
        if not str(hit.chunk_id).strip():
            raise ValueError(f"Retrieved hit at rank {idx} is missing payload chunk_id.")
        if not str(hit.document_id).strip():
            raise ValueError(f"Retrieved hit at rank {idx} is missing payload document_id.")
        if hit.embedding_model != expected_model_name:
            raise ValueError(
                f"Retrieved hit at rank {idx} belongs to embedding_model '{hit.embedding_model}', "
                f"expected '{expected_model_name}'."
            )


def _retrieve_unrestricted_top_k(
    *,
    query_text: str,
    provider: EmbeddingProviderProtocol,
    vector_store: QdrantVectorStore,
    expected_dimension: int,
    expected_model_name: str,
    top_k: int,
) -> tuple[list[VectorSearchHit], list[str], int, float, float]:
    """Run query-only Gemini embedding and unrestricted Qdrant search."""
    t_embed = time.perf_counter()
    query_vector = provider.embed_query(query_text)
    embed_latency_ms = round((time.perf_counter() - t_embed) * 1000.0, 3)

    _validate_query_vector(query_vector, expected_dimension)

    t_search = time.perf_counter()
    raw_hits = vector_store.search_vectors(
        spec=provider.spec,
        query_vector=query_vector,
        document_ids=None,
        limit=top_k,
    )
    search_latency_ms = round((time.perf_counter() - t_search) * 1000.0, 3)

    _validate_search_hits(raw_hits, expected_model_name=expected_model_name)
    deduped_hits, duplicate_chunk_ids = deduplicate_hits_by_chunk_id(raw_hits)
    return (
        deduped_hits,
        duplicate_chunk_ids,
        len(raw_hits),
        embed_latency_ms,
        search_latency_ms,
    )


def _evaluate_single_question(
    *,
    question: BenchmarkQuestion,
    config: BaselineEvalConfig,
    provider: EmbeddingProviderProtocol,
    vector_store: QdrantVectorStore,
) -> dict[str, Any]:
    """Execute retrieval for a single question using only its text, then score ground truth."""
    scope = "multi_document" if len(set(question.relevant_document_ids)) >= 2 else "single_document"
    relevant_chunk_ids = [str(cid) for cid in question.relevant_chunk_ids]
    relevant_document_ids = [str(did) for did in question.relevant_document_ids]

    try:
        (
            hits,
            duplicate_chunk_ids,
            raw_hit_count,
            embed_latency_ms,
            search_latency_ms,
        ) = _retrieve_unrestricted_top_k(
            query_text=question.question,
            provider=provider,
            vector_store=vector_store,
            expected_dimension=config.expected_dimension,
            expected_model_name=config.model_name,
            top_k=config.top_k,
        )
    except Exception as exc:
        return {
            "question_id": question.question_id,
            "question": question.question,
            "question_category": str(question.question_category),
            "difficulty": str(question.difficulty),
            "scope": scope,
            "relevance_grade": int(question.relevance_grade),
            "relevant_document_ids": relevant_document_ids,
            "relevant_chunk_ids": relevant_chunk_ids,
            "relevant_page_numbers": list(question.relevant_page_numbers),
            "status": "failed",
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "embed_latency_ms": None,
            "search_latency_ms": None,
            "total_latency_ms": None,
            "raw_hit_count": 0,
            "deduplicated_hit_count": 0,
            "duplicate_chunk_ids": [],
            "retrieved_hits": [],
            "missed_relevant_chunk_ids": list(relevant_chunk_ids),
            "metrics": None,
        }

    # Scoring happens strictly after retrieval returns hits.
    retrieved_chunk_ids = [str(h.chunk_id) for h in hits]
    retrieved_doc_ids = [str(h.document_id) for h in hits]

    metrics = evaluate_question_ranking(
        retrieved_chunk_ids=retrieved_chunk_ids,
        retrieved_document_ids=retrieved_doc_ids,
        relevant_chunk_ids=relevant_chunk_ids,
        relevant_document_ids=relevant_document_ids,
        question_relevance_grade=int(question.relevance_grade),
        binary_threshold=config.binary_relevance_threshold,
        deduplicate=False,
    )

    binary_rel = is_binary_relevant_question(
        int(question.relevance_grade),
        threshold=config.binary_relevance_threshold,
    )
    rel_chunk_set = set(relevant_chunk_ids) if binary_rel else set()
    rel_doc_set = set(relevant_document_ids) if binary_rel else set()
    retrieved_chunk_set = set(retrieved_chunk_ids)
    missed_chunk_ids = [cid for cid in relevant_chunk_ids if cid not in retrieved_chunk_set]

    ranked_hits_payload = [
        {
            "rank": rank,
            "point_id": str(hit.point_id),
            "chunk_id": str(hit.chunk_id),
            "document_id": str(hit.document_id),
            "page_number": int(hit.page_number),
            "chunk_index": int(hit.chunk_index),
            "score": round(float(hit.score), 6),
            "title": hit.title,
            "section_name": hit.section_name,
            "embedding_model": hit.embedding_model,
            "is_relevant": str(hit.chunk_id) in rel_chunk_set,
            "is_relevant_document": str(hit.document_id) in rel_doc_set,
        }
        for rank, hit in enumerate(hits, start=1)
    ]

    return {
        "question_id": question.question_id,
        "question": question.question,
        "question_category": str(question.question_category),
        "difficulty": str(question.difficulty),
        "scope": scope,
        "relevance_grade": int(question.relevance_grade),
        "relevant_document_ids": relevant_document_ids,
        "relevant_chunk_ids": relevant_chunk_ids,
        "relevant_page_numbers": list(question.relevant_page_numbers),
        "status": "succeeded",
        "error_type": None,
        "error_message": None,
        "embed_latency_ms": embed_latency_ms,
        "search_latency_ms": search_latency_ms,
        "total_latency_ms": round(embed_latency_ms + search_latency_ms, 3),
        "raw_hit_count": raw_hit_count,
        "deduplicated_hit_count": len(hits),
        "duplicate_chunk_ids": duplicate_chunk_ids,
        "retrieved_hits": ranked_hits_payload,
        "missed_relevant_chunk_ids": missed_chunk_ids,
        "metrics": metrics.to_dict(),
    }


def _build_group_breakdown(
    results: list[dict[str, Any]],
    *,
    key_field: str,
) -> dict[str, dict[str, Any]]:
    """Aggregate attempted/succeeded/failed counts and macro metrics grouped by a field."""
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in results:
        grouped[str(row[key_field])].append(row)

    breakdown: dict[str, dict[str, Any]] = {}
    for group_value in sorted(grouped.keys()):
        group_rows = grouped[group_value]
        metric_rows = [
            row["metrics"]
            for row in group_rows
            if row["status"] == "succeeded" and row["metrics"] is not None
        ]
        failed_count = sum(1 for row in group_rows if row["status"] != "succeeded")
        breakdown[group_value] = {
            "attempted": len(group_rows),
            "succeeded": len(metric_rows),
            "failed": failed_count,
            "metrics": aggregate_metric_rows(metric_rows),
        }
    return breakdown


def run_baseline_dense_evaluation(
    *,
    config: BaselineEvalConfig | None = None,
    settings: Settings | None = None,
    embedding_service: EmbeddingService | None = None,
    vector_store: QdrantVectorStore | None = None,
) -> dict[str, Any]:
    """Execute the baseline dense retrieval benchmark across all answerable queries."""
    resolved_config = config or BaselineEvalConfig()
    resolved_settings = settings or get_settings()
    resolved_embedding_service = embedding_service or EmbeddingService(resolved_settings)
    resolved_vector_store = vector_store or QdrantVectorStore(resolved_settings)

    dataset, benchmark_sha256, answerable_questions, excluded_unanswerable_ids = (
        _load_and_verify_benchmark(resolved_config)
    )
    provider = resolved_embedding_service.get_provider(resolved_config.model_name)
    collection_name = _validate_runtime_configuration(
        config=resolved_config,
        provider=provider,
        vector_store=resolved_vector_store,
    )

    started_utc = datetime.now(timezone.utc)
    per_question_results: list[dict[str, Any]] = []
    for question in answerable_questions:
        per_question_results.append(
            _evaluate_single_question(
                question=question,
                config=resolved_config,
                provider=provider,
                vector_store=resolved_vector_store,
            )
        )
    completed_utc = datetime.now(timezone.utc)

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

    aggregate_metrics = aggregate_metric_rows([r["metrics"] for r in succeeded_rows])
    embed_latencies = [float(r["embed_latency_ms"]) for r in succeeded_rows]
    search_latencies = [float(r["search_latency_ms"]) for r in succeeded_rows]
    total_latencies = [float(r["total_latency_ms"]) for r in succeeded_rows]

    return {
        "experiment_name": "phase8_baseline_dense_retrieval",
        "dataset_name": dataset.dataset_name,
        "dataset_version": dataset.dataset_version,
        "benchmark_path": str(resolved_config.benchmark_path.as_posix()),
        "benchmark_sha256": benchmark_sha256,
        "started_at_utc": started_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "completed_at_utc": completed_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "retrieval_configuration": {
            "provider": provider.spec.provider,
            "model": provider.spec.model_name,
            "task_type": EXPECTED_TASK_TYPE,
            "dimension": provider.spec.dimension,
            "normalize_embeddings": provider.spec.normalize_embeddings,
            "collection_name": collection_name,
            "qdrant_connection_mode": resolved_vector_store.connection_mode,
            "search_limit": resolved_config.top_k,
            "document_ids_filter": None,
            "score_threshold": None,
            "metadata_filters": None,
            "query_input_policy": "question_only",
            "binary_relevance_threshold": resolved_config.binary_relevance_threshold,
            "graded_ndcg_note": (
                "Question-level relevance_grade is applied uniformly to all relevant_chunk_ids "
                "for that question because benchmark_v1 does not define per-chunk grades."
            ),
        },
        "summary": {
            "total_benchmark_questions": len(dataset.questions),
            "answerable_evaluated_questions": len(answerable_questions),
            "excluded_unanswerable_questions": len(excluded_unanswerable_ids),
            "excluded_unanswerable_ids": excluded_unanswerable_ids,
            "succeeded_questions": len(succeeded_rows),
            "failed_questions_count": len(failed_rows),
            "errors_present": len(failed_rows) > 0,
        },
        "aggregate_metrics": aggregate_metrics,
        "breakdowns": {
            "by_category": _build_group_breakdown(per_question_results, key_field="question_category"),
            "by_difficulty": _build_group_breakdown(per_question_results, key_field="difficulty"),
            "by_scope": _build_group_breakdown(per_question_results, key_field="scope"),
            "by_relevance_grade": _build_group_breakdown(per_question_results, key_field="relevance_grade"),
        },
        "latency_ms": {
            "embed_query": summarize_latencies_ms(embed_latencies),
            "qdrant_search": summarize_latencies_ms(search_latencies),
            "end_to_end_retrieval": summarize_latencies_ms(total_latencies),
        },
        "errors": failed_rows,
        "per_question_results": per_question_results,
    }


def _format_metric_table_rows(metrics: dict[str, float]) -> list[str]:
    if not metrics:
        return ["| *(no succeeded questions)* | - |"]
    ordered_keys = [
        ("recall_at_1", "Recall@1"),
        ("recall_at_3", "Recall@3"),
        ("recall_at_5", "Recall@5"),
        ("recall_at_10", "Recall@10"),
        ("precision_at_1", "Precision@1"),
        ("precision_at_3", "Precision@3"),
        ("precision_at_5", "Precision@5"),
        ("precision_at_10", "Precision@10"),
        ("mrr_at_10", "MRR@10"),
        ("ndcg_at_10", "nDCG@10"),
        ("hit_rate_at_1", "HitRate@1 (diag)"),
        ("hit_rate_at_3", "HitRate@3 (diag)"),
        ("hit_rate_at_5", "HitRate@5 (diag)"),
        ("hit_rate_at_10", "HitRate@10 (diag)"),
        ("doc_recall_at_1", "DocRecall@1 (diag)"),
        ("doc_recall_at_3", "DocRecall@3 (diag)"),
        ("doc_recall_at_5", "DocRecall@5 (diag)"),
        ("doc_recall_at_10", "DocRecall@10 (diag)"),
    ]
    lines: list[str] = []
    for key, label in ordered_keys:
        if key in metrics:
            lines.append(f"| {label} | {metrics[key]:.4f} |")
    return lines


def format_markdown_report(report: dict[str, Any]) -> str:
    """Render human-readable Markdown summary from a completed baseline report payload."""
    cfg = report["retrieval_configuration"]
    summary = report["summary"]
    agg = report["aggregate_metrics"]
    lat = report["latency_ms"]

    lines = [
        "# ResearchLens AI — Phase 8 Baseline Dense Retrieval Report",
        "",
        f"- **Dataset:** `{report['dataset_name']}` (`v{report['dataset_version']}`)",
        f"- **Benchmark SHA-256:** `{report['benchmark_sha256']}`",
        f"- **Run Window (UTC):** `{report['started_at_utc']}` -> `{report['completed_at_utc']}`",
        f"- **Configuration:** `{cfg['provider']}` / `{cfg['model']}` (`{cfg['dimension']}d`, `{cfg['task_type']}`), collection `{cfg['collection_name']}`, `limit={cfg['search_limit']}`, `document_ids=None`, no thresholds/filters",
        f"- **Coverage:** `{summary['succeeded_questions']}/{summary['answerable_evaluated_questions']}` answerable succeeded (`{summary['failed_questions_count']}` failed; `{summary['excluded_unanswerable_questions']}` unanswerable excluded)",
        "",
        "## Aggregate Macro Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        *_format_metric_table_rows(agg),
        "",
        f"> Note: {cfg['graded_ndcg_note']}",
        "",
        "## Latency Summary (ms)",
        "",
        "| Stage | Count | Mean | Min | P50 | P95 | Max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for stage_key, label in [
        ("embed_query", "Gemini `embed_query`"),
        ("qdrant_search", "Qdrant `search_vectors`"),
        ("end_to_end_retrieval", "Total per-query retrieval"),
    ]:
        stats = lat[stage_key]
        lines.append(
            f"| {label} | {int(stats['count'])} | {stats['mean_ms']:.2f} | {stats['min_ms']:.2f} | "
            f"{stats['p50_ms']:.2f} | {stats['p95_ms']:.2f} | {stats['max_ms']:.2f} |"
        )

    for section_key, section_title in [
        ("by_category", "Breakdown by Category"),
        ("by_difficulty", "Breakdown by Difficulty"),
        ("by_scope", "Breakdown by Scope"),
    ]:
        lines.extend(
            [
                "",
                f"## {section_title}",
                "",
                "| Group | Succeeded / Attempted | Recall@1 | Recall@5 | Recall@10 | Precision@5 | MRR@10 | nDCG@10 |",
                "| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for group_name, payload in report["breakdowns"][section_key].items():
            m = payload["metrics"]
            if m:
                lines.append(
                    f"| `{group_name}` | {payload['succeeded']}/{payload['attempted']} | "
                    f"{m['recall_at_1']:.4f} | {m['recall_at_5']:.4f} | {m['recall_at_10']:.4f} | "
                    f"{m['precision_at_5']:.4f} | {m['mrr_at_10']:.4f} | {m['ndcg_at_10']:.4f} |"
                )
            else:
                lines.append(
                    f"| `{group_name}` | {payload['succeeded']}/{payload['attempted']} | - | - | - | - | - | - |"
                )

    if report["errors"]:
        lines.extend(["", "## Failed Questions", ""])
        for err in report["errors"]:
            lines.append(
                f"- `{err['question_id']}` (`{err['question_category']}`): `{err['error_type']}` — {err['error_message']}"
            )

    return "\n".join(lines) + "\n"


def write_baseline_reports(
    report: dict[str, Any],
    *,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    timestamp_slug: str | None = None,
) -> tuple[Path, Path]:
    """Persist JSON and Markdown baseline evaluation reports under evaluation/results/."""
    results_dir.mkdir(parents=True, exist_ok=True)
    slug = timestamp_slug or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = results_dir / f"baseline_dense_v1_{slug}.json"
    md_path = results_dir / f"baseline_dense_v1_{slug}.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(format_markdown_report(report), encoding="utf-8")
    return json_path, md_path


def main() -> int:
    """CLI entry point for executing the live Phase 8 dense retrieval baseline."""
    parser = argparse.ArgumentParser(
        description="Run ResearchLens AI Phase 8 baseline dense retrieval evaluation."
    )
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCHMARK_PATH)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--expected-sha256", type=str, default=FROZEN_BENCHMARK_SHA256)
    args = parser.parse_args()

    config = BaselineEvalConfig(
        benchmark_path=args.benchmark,
        expected_sha256=args.expected_sha256,
        results_dir=args.results_dir,
    )
    report = run_baseline_dense_evaluation(config=config)
    json_path, md_path = write_baseline_reports(report, results_dir=args.results_dir)
    print(f"Saved JSON report: {json_path}")
    print(f"Saved Markdown report: {md_path}")
    print(f"Succeeded: {report['summary']['succeeded_questions']}/{report['summary']['answerable_evaluated_questions']}")
    if report["errors"]:
        print(f"Failed queries: {len(report['errors'])}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
