"""Retrieval evaluation runners and experiment pipelines for ResearchLens AI."""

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
    format_markdown_report,
    run_baseline_dense_evaluation,
    write_baseline_reports,
)
from evaluation.experiments.bm25_and_hybrid_eval import (
    DEFAULT_DENSE_BASELINE_REPORT_PATH,
    BM25HybridEvalConfig,
    build_three_way_comparison,
    load_preserved_dense_baseline,
    run_bm25_only_evaluation,
    run_hybrid_rrf_evaluation,
    write_phase83_reports,
)

__all__ = [
    "BaselineEvalConfig",
    "BM25HybridEvalConfig",
    "DEFAULT_BENCHMARK_PATH",
    "DEFAULT_DENSE_BASELINE_REPORT_PATH",
    "DEFAULT_RESULTS_DIR",
    "EXPECTED_COLLECTION_NAME",
    "EXPECTED_DIMENSION",
    "EXPECTED_MODEL_NAME",
    "EXPECTED_PROVIDER",
    "EXPECTED_TASK_TYPE",
    "FROZEN_BENCHMARK_SHA256",
    "TOP_K",
    "build_three_way_comparison",
    "format_markdown_report",
    "load_preserved_dense_baseline",
    "run_baseline_dense_evaluation",
    "run_bm25_only_evaluation",
    "run_hybrid_rrf_evaluation",
    "write_baseline_reports",
    "write_phase83_reports",
]
