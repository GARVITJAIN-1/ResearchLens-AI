"""Pure, retrieval-engine-independent IR metric functions for ResearchLens AI."""

from evaluation.metrics.retrieval_metrics import (
    DEFAULT_BINARY_RELEVANCE_THRESHOLD,
    DEFAULT_TOP_KS,
    QuestionRankingMetrics,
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

__all__ = [
    "DEFAULT_BINARY_RELEVANCE_THRESHOLD",
    "DEFAULT_TOP_KS",
    "QuestionRankingMetrics",
    "aggregate_metric_rows",
    "build_question_grade_map",
    "compute_doc_recall_at_k",
    "deduplicate_hits_by_chunk_id",
    "deduplicate_preserving_order",
    "evaluate_question_ranking",
    "hit_rate_at_k",
    "is_binary_relevant_question",
    "mrr_at_k",
    "ndcg_at_k",
    "precision_at_k",
    "recall_at_k",
    "summarize_latencies_ms",
]
