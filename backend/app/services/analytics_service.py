"""Read-only analytics aggregation across Neon PostgreSQL, Qdrant Cloud, and evaluation results."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from statistics import median
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation, Message, MessageRole
from app.models.document import Document, EmbeddingStatus, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from app.models.embedding_experiment import EmbeddingExperiment
from app.rag.vector_store import QdrantVectorStore
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    CorpusAnalyticsSummary,
    DocumentAnalyticsItem,
    EmbeddingExperimentAnalyticsItem,
    EmbeddingTelemetrySummary,
    EvaluationAnalyticsSummary,
    EvaluationRunSummary,
    QdrantAnalyticsSummary,
    QdrantCollectionAnalytics,
    RagQueryTelemetrySummary,
    SweepConfigSummary,
)
from app.services.embedding_workflow import get_collections_status

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_EVAL_RESULTS_DIR = _REPO_ROOT / "evaluation" / "results"


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(ordered[0], 2)
    rank = (len(ordered) - 1) * pct
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    interpolated = ordered[low] + (ordered[high] - ordered[low]) * frac
    return round(interpolated, 2)


def _as_optional_float(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def _as_int(value: Any, default: int = 0) -> int:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value)
    return default


def _infer_eval_mode(filename: str, payload: dict[str, Any]) -> str:
    explicit = payload.get("retrieval_mode")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()
    name = str(payload.get("experiment_name") or filename).lower()
    if "dense" in name:
        return "dense_baseline"
    if "bm25" in name:
        return "bm25_only"
    if "hybrid" in name:
        return "hybrid_rrf"
    return "unknown"


def _extract_eval_median_latency(payload: dict[str, Any]) -> float | None:
    latency_section = payload.get("latency_ms")
    if not isinstance(latency_section, dict):
        return None
    for key in ("total_ms", "end_to_end_retrieval", "bm25_search_ms"):
        bucket = latency_section.get(key)
        if isinstance(bucket, dict):
            p50 = _as_optional_float(bucket.get("p50_ms"))
            if p50 is not None:
                return round(p50, 2)
    return None


def load_evaluation_analytics(
    results_dir: Path | None = None,
) -> EvaluationAnalyticsSummary:
    """Safely parse existing evaluation JSON reports without fabricating missing data."""
    target_dir = (results_dir or _DEFAULT_EVAL_RESULTS_DIR).resolve()
    if not target_dir.exists() or not target_dir.is_dir():
        return EvaluationAnalyticsSummary(
            source_directory="evaluation/results",
            error="Evaluation results directory was not found.",
        )

    runs: list[EvaluationRunSummary] = []
    sweep_configs: list[SweepConfigSummary] = []
    sweep_caution: str | None = None
    benchmark_sha256: str | None = None

    for json_path in sorted(target_dir.glob("*.json")):
        try:
            resolved = json_path.resolve()
            resolved.relative_to(target_dir)
            raw = json.loads(resolved.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("Skipping unreadable evaluation file %s: %s", json_path.name, exc)
            continue

        if not isinstance(raw, dict):
            continue

        if isinstance(raw.get("benchmark_sha256"), str) and not benchmark_sha256:
            benchmark_sha256 = raw["benchmark_sha256"]

        # Single-mode retrieval evaluation report (Phase 8 / 8.3)
        agg = raw.get("aggregate_metrics")
        summary = raw.get("summary")
        if isinstance(agg, dict) and isinstance(summary, dict):
            runs.append(
                EvaluationRunSummary(
                    filename=json_path.name,
                    experiment_name=str(raw.get("experiment_name") or json_path.stem),
                    retrieval_mode=_infer_eval_mode(json_path.name, raw),
                    dataset_name=raw.get("dataset_name") if isinstance(raw.get("dataset_name"), str) else None,
                    benchmark_sha256=raw.get("benchmark_sha256") if isinstance(raw.get("benchmark_sha256"), str) else None,
                    completed_at_utc=raw.get("completed_at_utc") if isinstance(raw.get("completed_at_utc"), str) else None,
                    evaluated_questions=_as_int(summary.get("answerable_evaluated_questions")),
                    succeeded_questions=_as_int(summary.get("succeeded_questions")),
                    failed_questions=_as_int(summary.get("failed_questions_count")),
                    recall_at_1=_as_optional_float(agg.get("recall_at_1")),
                    recall_at_3=_as_optional_float(agg.get("recall_at_3")),
                    recall_at_5=_as_optional_float(agg.get("recall_at_5")),
                    recall_at_10=_as_optional_float(agg.get("recall_at_10")),
                    precision_at_5=_as_optional_float(agg.get("precision_at_5")),
                    mrr_at_10=_as_optional_float(agg.get("mrr_at_10")),
                    ndcg_at_10=_as_optional_float(agg.get("ndcg_at_10")),
                    hit_rate_at_5=_as_optional_float(agg.get("hit_rate_at_5")),
                    hit_rate_at_10=_as_optional_float(agg.get("hit_rate_at_10")),
                    doc_recall_at_10=_as_optional_float(agg.get("doc_recall_at_10")),
                    median_eval_latency_ms=_extract_eval_median_latency(raw),
                )
            )

        # Exploratory RRF sweep table (Phase 8.4)
        rows = raw.get("comparison_rows")
        if isinstance(rows, list):
            if isinstance(raw.get("research_caution"), str):
                sweep_caution = raw["research_caution"]
            parsed_rows: list[SweepConfigSummary] = []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                metrics = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
                parsed_rows.append(
                    SweepConfigSummary(
                        config_id=str(row.get("config_id") or "unknown"),
                        is_preserved_reference=bool(row.get("is_preserved_reference", False)),
                        dense_weight=float(row.get("dense_weight", 0.0)),
                        bm25_weight=float(row.get("bm25_weight", 0.0)),
                        candidate_k=max(1, _as_int(row.get("candidate_k"), default=10)),
                        recall_at_5=_as_optional_float(metrics.get("recall_at_5")),
                        recall_at_10=_as_optional_float(metrics.get("recall_at_10")),
                        mrr_at_10=_as_optional_float(metrics.get("mrr_at_10")),
                        ndcg_at_10=_as_optional_float(metrics.get("ndcg_at_10")),
                        hit_rate_at_10=_as_optional_float(metrics.get("hit_rate_at_10")),
                    )
                )
            if parsed_rows:
                sweep_configs = parsed_rows

    primary: EvaluationRunSummary | None = None
    hybrid_runs = [run for run in runs if run.retrieval_mode == "hybrid_rrf"]
    if hybrid_runs:
        primary = hybrid_runs[-1]
    elif runs:
        primary = runs[-1]

    return EvaluationAnalyticsSummary(
        source_directory="evaluation/results",
        benchmark_sha256=benchmark_sha256,
        primary_eval_run=primary,
        runs=runs,
        sweep_configs=sweep_configs,
        sweep_caution=sweep_caution,
    )


def get_analytics_overview(
    *,
    db: Session,
    vector_store: QdrantVectorStore,
    eval_results_dir: Path | None = None,
) -> AnalyticsOverviewResponse:
    """Compute live analytics from Neon PostgreSQL, Qdrant Cloud, and evaluation JSON reports."""
    docs = list(db.scalars(select(Document).order_by(Document.created_at.desc())).all())
    actual_chunk_rows = int(db.scalar(select(func.count()).select_from(DocumentChunk)) or 0)

    processing_breakdown: dict[str, int] = {s.value: 0 for s in ProcessingStatus}
    embedding_breakdown: dict[str, int] = {s.value: 0 for s in EmbeddingStatus}
    for doc in docs:
        p_key = doc.processing_status.value
        e_key = doc.embedding_status.value
        processing_breakdown[p_key] = processing_breakdown.get(p_key, 0) + 1
        embedding_breakdown[e_key] = embedding_breakdown.get(e_key, 0) + 1

    corpus = CorpusAnalyticsSummary(
        total_documents=len(docs),
        completed_documents=sum(1 for d in docs if d.processing_status == ProcessingStatus.COMPLETED),
        embedded_documents=sum(1 for d in docs if d.embedding_status == EmbeddingStatus.COMPLETED),
        total_pages=sum(d.total_pages for d in docs),
        total_chunks=sum(d.total_chunks for d in docs),
        actual_chunk_rows=actual_chunk_rows,
        embedded_chunks=sum(d.embedded_chunks_count for d in docs),
        processing_status_breakdown=processing_breakdown,
        embedding_status_breakdown=embedding_breakdown,
        documents=[
            DocumentAnalyticsItem(
                id=d.id,
                title=d.title,
                original_filename=d.original_filename,
                publication_year=d.publication_year,
                total_pages=d.total_pages,
                total_chunks=d.total_chunks,
                embedded_chunks_count=d.embedded_chunks_count,
                processing_status=d.processing_status.value,
                embedding_status=d.embedding_status.value,
                embedding_model=d.embedding_model,
                embedding_collection=d.embedding_collection,
                created_at=d.created_at,
            )
            for d in docs
        ],
    )

    # Qdrant Cloud summary (isolated from Postgres failure)
    qdrant_connected, qdrant_error = vector_store.check_health()
    qdrant_collections: list[QdrantCollectionAnalytics] = []
    if qdrant_connected:
        try:
            coll_resp = get_collections_status(vector_store)
            qdrant_connected = coll_resp.qdrant_connected
            if coll_resp.error:
                qdrant_error = coll_resp.error
            for col in coll_resp.collections:
                qdrant_collections.append(
                    QdrantCollectionAnalytics(
                        collection_name=col.collection_name,
                        model_name=col.model_name,
                        exists=col.exists,
                        vectors_count=col.vectors_count,
                        expected_dimension=col.expected_dimension,
                        actual_dimension=col.actual_dimension,
                        dimension_valid=col.dimension_valid,
                        status=col.status,
                    )
                )
        except Exception as exc:  # pragma: no cover - defensive cloud boundary
            qdrant_error = str(exc)

    qdrant = QdrantAnalyticsSummary(
        connected=qdrant_connected,
        connection_mode=vector_store.connection_mode,
        error=qdrant_error,
        total_vectors=sum(c.vectors_count for c in qdrant_collections if c.exists),
        collections=qdrant_collections,
    )

    # EmbeddingExperiment records (document-embedding runs only)
    experiments = list(
        db.scalars(select(EmbeddingExperiment).order_by(EmbeddingExperiment.created_at.desc())).all()
    )
    completed_exp_times = [
        float(exp.embedding_time_seconds)
        for exp in experiments
        if exp.status == "COMPLETED" and exp.embedding_time_seconds > 0
    ]
    embedding_telemetry = EmbeddingTelemetrySummary(
        total_runs=len(experiments),
        completed_runs=sum(1 for exp in experiments if exp.status == "COMPLETED"),
        failed_runs=sum(1 for exp in experiments if exp.status != "COMPLETED"),
        total_chunks_processed=sum(exp.num_chunks for exp in experiments if exp.status == "COMPLETED"),
        median_embedding_time_seconds=(
            round(median(completed_exp_times), 2) if completed_exp_times else None
        ),
        recent_runs=[
            EmbeddingExperimentAnalyticsItem(
                id=exp.id,
                document_id=exp.document_id,
                embedding_model=exp.embedding_model,
                collection_name=exp.collection_name,
                num_chunks=exp.num_chunks,
                embedding_time_seconds=round(float(exp.embedding_time_seconds), 3),
                total_vector_count=exp.total_vector_count,
                status=exp.status,
                error_message=exp.error_message,
                created_at=exp.created_at,
            )
            for exp in experiments[:15]
        ],
    )

    # Live RAG chat query telemetry (strictly assistant turns)
    total_conversations = int(db.scalar(select(func.count()).select_from(Conversation)) or 0)
    assistant_msgs = list(
        db.scalars(select(Message).where(Message.role == MessageRole.ASSISTANT)).all()
    )
    retrieval_latencies: list[float] = []
    generation_latencies: list[float] = []
    strategy_counts: dict[str, int] = {}
    total_tokens = 0
    abstained_turns = 0

    for msg in assistant_msgs:
        if msg.abstained:
            abstained_turns += 1
        meta = msg.rag_metadata_json if isinstance(msg.rag_metadata_json, dict) else {}
        strategy = meta.get("retrieval_strategy")
        if isinstance(strategy, str) and strategy:
            strategy_counts[strategy] = strategy_counts.get(strategy, 0) + 1
        tokens = _as_int(meta.get("total_tokens"), default=0)
        total_tokens += max(0, tokens)

        ret_ms = _as_optional_float(meta.get("retrieval_latency_ms"))
        # Exclude 0.0 short-circuit abstentions (e.g., empty scope Gate 1) from retrieval latency stats.
        if ret_ms is not None and (not msg.abstained or ret_ms > 0.0):
            retrieval_latencies.append(ret_ms)

        gen_ms = _as_optional_float(meta.get("generation_latency_ms"))
        if gen_ms is not None and gen_ms > 0.0:
            generation_latencies.append(gen_ms)

    rag_telemetry = RagQueryTelemetrySummary(
        total_conversations=total_conversations,
        total_assistant_turns=len(assistant_msgs),
        executed_retrieval_turns=len(retrieval_latencies),
        abstained_turns=abstained_turns,
        median_retrieval_latency_ms=(
            round(median(retrieval_latencies), 2) if retrieval_latencies else None
        ),
        p95_retrieval_latency_ms=_percentile(retrieval_latencies, 0.95),
        median_generation_latency_ms=(
            round(median(generation_latencies), 2) if generation_latencies else None
        ),
        total_tokens_used=total_tokens,
        strategy_counts=strategy_counts,
    )

    evaluation = load_evaluation_analytics(eval_results_dir)

    return AnalyticsOverviewResponse(
        generated_at=datetime.now(timezone.utc),
        corpus=corpus,
        qdrant=qdrant,
        embedding_telemetry=embedding_telemetry,
        rag_telemetry=rag_telemetry,
        evaluation=evaluation,
    )
