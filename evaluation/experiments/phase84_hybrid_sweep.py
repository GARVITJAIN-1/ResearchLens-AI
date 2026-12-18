"""Phase 8.4 controlled RRF weight & candidate-pool sweep over frozen Benchmark v1.

Exploratory analysis only: does NOT alter production config defaults, BM25/dense
behavior, frozen benchmark files, or previously saved baseline reports.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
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
from app.rag.bm25 import BM25Retriever
from app.rag.embeddings import EmbeddingService
from app.rag.hybrid_retriever import fuse_rrf
from app.rag.vector_store import QdrantVectorStore
from evaluation.experiments.baseline_dense_eval import (
    DEFAULT_BENCHMARK_PATH,
    DEFAULT_RESULTS_DIR,
    EXPECTED_COLLECTION_NAME,
    EXPECTED_DIMENSION,
    EXPECTED_PROVIDER,
    EXPECTED_TASK_TYPE,
    FROZEN_BENCHMARK_SHA256,
    TOP_K,
    BaselineEvalConfig,
    _load_and_verify_benchmark,
)
from evaluation.experiments.bm25_and_hybrid_eval import (
    DEFAULT_DENSE_BASELINE_REPORT_PATH,
    _build_experiment_report,
    _failed_question_record,
    _score_retrieved_hits,
    load_preserved_dense_baseline,
)
from evaluation.metrics.retrieval_metrics import DEFAULT_BINARY_RELEVANCE_THRESHOLD

DEFAULT_BM25_BASELINE_REPORT_PATH = Path(
    "evaluation/results/bm25_only_v1_20261217T162532Z.json"
)
DEFAULT_EQUAL_HYBRID_REPORT_PATH = Path(
    "evaluation/results/hybrid_rrf_v1_20261217T162532Z.json"
)

DENSE_ZERO_HIT_IDS: tuple[str, ...] = (
    "rl-003",
    "rl-010",
    "rl-011",
    "rl-013",
    "rl-020",
    "rl-031",
)


@dataclass(frozen=True)
class RRFExperimentVariant:
    """Single predefined RRF hyperparameter configuration."""

    variant_id: str
    dense_weight: float
    bm25_weight: float
    candidate_k: int
    rrf_k: int = 60
    top_k: int = TOP_K


DEFAULT_RRF_VARIANTS: tuple[RRFExperimentVariant, ...] = (
    RRFExperimentVariant("rrf_wd050_wb100_k25", dense_weight=0.50, bm25_weight=1.0, candidate_k=25),
    RRFExperimentVariant("rrf_wd025_wb100_k25", dense_weight=0.25, bm25_weight=1.0, candidate_k=25),
    RRFExperimentVariant("rrf_wd075_wb100_k25", dense_weight=0.75, bm25_weight=1.0, candidate_k=25),
    RRFExperimentVariant("rrf_wd050_wb100_k50", dense_weight=0.50, bm25_weight=1.0, candidate_k=50),
    RRFExperimentVariant("rrf_wd025_wb100_k50", dense_weight=0.25, bm25_weight=1.0, candidate_k=50),
    RRFExperimentVariant("rrf_wd075_wb100_k50", dense_weight=0.75, bm25_weight=1.0, candidate_k=50),
)


def _load_optional_preserved_report(
    report_path: Path,
    *,
    expected_sha256: str | None,
) -> dict[str, Any]:
    return load_preserved_dense_baseline(
        report_path,
        expected_benchmark_sha256=expected_sha256,
    )


def run_controlled_rrf_sweep(
    *,
    db: Session,
    benchmark_path: Path = DEFAULT_BENCHMARK_PATH,
    expected_sha256: str | None = FROZEN_BENCHMARK_SHA256,
    dense_baseline_path: Path = DEFAULT_DENSE_BASELINE_REPORT_PATH,
    bm25_baseline_path: Path = DEFAULT_BM25_BASELINE_REPORT_PATH,
    equal_hybrid_path: Path = DEFAULT_EQUAL_HYBRID_REPORT_PATH,
    variants: tuple[RRFExperimentVariant, ...] = DEFAULT_RRF_VARIANTS,
    require_frozen_v1_counts: bool = True,
    settings: Settings | None = None,
    embedding_service: EmbeddingService | None = None,
    vector_store: QdrantVectorStore | None = None,
    bm25_retriever: BM25Retriever | None = None,
) -> dict[str, Any]:
    """Run controlled RRF weight & candidate-pool experiments over frozen Benchmark v1."""
    resolved_settings = settings or get_settings()
    resolved_emb = embedding_service or EmbeddingService(resolved_settings)
    resolved_vs = vector_store or QdrantVectorStore(resolved_settings)
    resolved_bm25 = bm25_retriever or BM25Retriever(
        resolved_settings,
        k1=resolved_settings.BM25_K1,
        b=resolved_settings.BM25_B,
    )

    dataset, benchmark_sha256, answerable_questions, excluded_ids = _load_and_verify_benchmark(
        BaselineEvalConfig(
            benchmark_path=benchmark_path,
            expected_sha256=expected_sha256,
            require_frozen_v1_counts=require_frozen_v1_counts,
        )
    )

    dense_baseline = _load_optional_preserved_report(dense_baseline_path, expected_sha256=expected_sha256)
    bm25_baseline = _load_optional_preserved_report(bm25_baseline_path, expected_sha256=expected_sha256)
    equal_hybrid_baseline = _load_optional_preserved_report(equal_hybrid_path, expected_sha256=expected_sha256)

    provider = resolved_emb.get_provider(resolved_settings.resolved_embedding_model)
    spec = provider.spec
    collection_name = resolved_vs.collection_name_for_model(spec.model_name)

    t_warm = time.perf_counter()
    corpus_index = resolved_bm25.get_index(db)
    bm25_index_warm_ms = round((time.perf_counter() - t_warm) * 1000.0, 3)

    distinct_candidate_ks = sorted({v.candidate_k for v in variants})
    started_utc = datetime.now(timezone.utc)

    # Fetch real live candidates ONCE per question for each candidate_k (25 and 50)
    # so every weight variant sees identical retrieved dense/BM25 pools without duplicate API charges.
    question_pools: dict[str, dict[str, Any]] = {}
    for question in answerable_questions:
        qid = question.question_id
        try:
            t_emb = time.perf_counter()
            query_vector = provider.embed_query(question.question)
            embed_ms = round((time.perf_counter() - t_emb) * 1000.0, 3)

            if len(query_vector) != spec.dimension or not all(
                isinstance(v, (int, float)) and math.isfinite(float(v)) for v in query_vector
            ):
                raise ValueError(f"Invalid query vector for {qid} (dim={len(query_vector)}).")

            pools_by_k: dict[int, dict[str, Any]] = {}
            for cand_k in distinct_candidate_ks:
                t_dense = time.perf_counter()
                dense_hits = resolved_vs.search_vectors(
                    spec=spec,
                    query_vector=query_vector,
                    document_ids=None,
                    limit=cand_k,
                )
                dense_ms = round((time.perf_counter() - t_dense) * 1000.0, 3)

                t_bm25 = time.perf_counter()
                bm25_hits = resolved_bm25.search(
                    db=db,
                    query=question.question,
                    document_ids=None,
                    limit=cand_k,
                )
                bm25_ms = round((time.perf_counter() - t_bm25) * 1000.0, 3)

                pools_by_k[cand_k] = {
                    "dense_hits": dense_hits,
                    "bm25_hits": bm25_hits,
                    "dense_ms": dense_ms,
                    "bm25_ms": bm25_ms,
                }

            question_pools[qid] = {
                "status": "succeeded",
                "embed_ms": embed_ms,
                "pools_by_k": pools_by_k,
            }
        except Exception as exc:
            question_pools[qid] = {
                "status": "failed",
                "exception": exc,
            }

    variant_reports: dict[str, dict[str, Any]] = {}
    for variant in variants:
        v_start = datetime.now(timezone.utc)
        per_question_rows: list[dict[str, Any]] = []
        for question in answerable_questions:
            pool_entry = question_pools[question.question_id]
            if pool_entry["status"] != "succeeded":
                per_question_rows.append(
                    _failed_question_record(
                        question=question,
                        mode=variant.variant_id,
                        exc=pool_entry["exception"],
                    )
                )
                continue

            cand_pool = pool_entry["pools_by_k"][variant.candidate_k]
            t_fuse = time.perf_counter()
            fused_hits, _d_drop, _b_drop = fuse_rrf(
                dense_hits=cand_pool["dense_hits"],
                bm25_hits=cand_pool["bm25_hits"],
                k_rrf=variant.rrf_k,
                dense_weight=variant.dense_weight,
                bm25_weight=variant.bm25_weight,
                top_k=variant.top_k,
            )
            fusion_ms = round((time.perf_counter() - t_fuse) * 1000.0, 3)
            embed_ms = float(pool_entry["embed_ms"])
            dense_ms = float(cand_pool["dense_ms"])
            bm25_ms = float(cand_pool["bm25_ms"])
            total_ms = round(embed_ms + dense_ms + bm25_ms + fusion_ms, 3)

            per_question_rows.append(
                _score_retrieved_hits(
                    question=question,
                    mode=variant.variant_id,
                    hits=fused_hits,
                    raw_hit_count=len(fused_hits),
                    duplicate_chunk_ids=[],
                    timings_ms={
                        "embed_query_ms": embed_ms,
                        "dense_search_ms": dense_ms,
                        "bm25_search_ms": bm25_ms,
                        "fusion_ms": fusion_ms,
                        "total_ms": total_ms,
                    },
                    binary_threshold=DEFAULT_BINARY_RELEVANCE_THRESHOLD,
                )
            )
        v_end = datetime.now(timezone.utc)

        variant_reports[variant.variant_id] = _build_experiment_report(
            experiment_name=f"phase8_4_{variant.variant_id}",
            mode=variant.variant_id,
            dataset_name=dataset.dataset_name,
            dataset_version=dataset.dataset_version,
            benchmark_path=benchmark_path,
            benchmark_sha256=benchmark_sha256,
            total_questions=len(dataset.questions),
            answerable_count=len(answerable_questions),
            excluded_unanswerable_ids=excluded_ids,
            started_utc=v_start,
            completed_utc=v_end,
            retrieval_configuration={
                "variant_id": variant.variant_id,
                "provider": EXPECTED_PROVIDER,
                "model": spec.model_name,
                "task_type": EXPECTED_TASK_TYPE,
                "dimension": EXPECTED_DIMENSION,
                "collection_name": collection_name,
                "bm25_k1": resolved_settings.BM25_K1,
                "bm25_b": resolved_settings.BM25_B,
                "corpus_chunks_indexed": corpus_index.corpus_size,
                "bm25_index_build_latency_ms": bm25_index_warm_ms,
                "candidate_k": variant.candidate_k,
                "rrf_k": variant.rrf_k,
                "dense_weight": variant.dense_weight,
                "bm25_weight": variant.bm25_weight,
                "search_limit": variant.top_k,
                "document_ids_filter": None,
                "query_input_policy": "question_only",
                "binary_relevance_threshold": DEFAULT_BINARY_RELEVANCE_THRESHOLD,
            },
            per_question_results=per_question_rows,
        )

    completed_utc = datetime.now(timezone.utc)

    # Assemble clean cross-variant summary alongside preserved baselines
    baselines_meta = [
        ("dense_baseline", dense_baseline, {"dense_weight": 1.0, "bm25_weight": 0.0, "candidate_k": 10}),
        ("bm25_only", bm25_baseline, {"dense_weight": 0.0, "bm25_weight": 1.0, "candidate_k": 10}),
        ("hybrid_wd100_wb100_k25", equal_hybrid_baseline, {"dense_weight": 1.0, "bm25_weight": 1.0, "candidate_k": 25}),
    ]
    comparison_rows: list[dict[str, Any]] = []
    for name, rep, params in baselines_meta:
        agg = rep.get("aggregate_metrics") or {}
        summary = rep.get("summary") or {}
        comparison_rows.append(
            {
                "config_id": name,
                "is_preserved_reference": True,
                **params,
                "succeeded": summary.get("succeeded_questions"),
                "failed": summary.get("failed_questions_count"),
                "metrics": agg,
                "breakdowns": rep.get("breakdowns"),
                "latency_ms": rep.get("latency_ms"),
                "zero_hit_questions": {
                    row["question_id"]: {
                        "recall_at_10": (row.get("metrics") or {}).get("recall_at_10"),
                        "mrr_at_10": (row.get("metrics") or {}).get("mrr_at_10"),
                    }
                    for row in rep.get("per_question_results", [])
                    if row["question_id"] in DENSE_ZERO_HIT_IDS
                },
            }
        )

    for variant in variants:
        rep = variant_reports[variant.variant_id]
        comparison_rows.append(
            {
                "config_id": variant.variant_id,
                "is_preserved_reference": False,
                "dense_weight": variant.dense_weight,
                "bm25_weight": variant.bm25_weight,
                "candidate_k": variant.candidate_k,
                "succeeded": rep["summary"]["succeeded_questions"],
                "failed": rep["summary"]["failed_questions_count"],
                "metrics": rep["aggregate_metrics"],
                "breakdowns": rep["breakdowns"],
                "latency_ms": rep["latency_ms"],
                "zero_hit_questions": {
                    row["question_id"]: {
                        "recall_at_10": (row.get("metrics") or {}).get("recall_at_10"),
                        "mrr_at_10": (row.get("metrics") or {}).get("mrr_at_10"),
                    }
                    for row in rep["per_question_results"]
                    if row["question_id"] in DENSE_ZERO_HIT_IDS
                },
            }
        )

    return {
        "experiment_name": "phase8_4_controlled_hybrid_optimization",
        "research_caution": (
            "Exploratory in-benchmark comparison over the 35 answerable Benchmark v1 queries. "
            "Do NOT claim out-of-sample generalization from these results without independent held-out evaluation."
        ),
        "benchmark_path": str(benchmark_path.as_posix()),
        "benchmark_sha256": benchmark_sha256,
        "preserved_reference_reports": {
            "dense_baseline": str(dense_baseline_path.as_posix()),
            "bm25_only": str(bm25_baseline_path.as_posix()),
            "equal_hybrid_rrf": str(equal_hybrid_path.as_posix()),
        },
        "started_at_utc": started_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "completed_at_utc": completed_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "comparison_rows": comparison_rows,
        "variant_reports": variant_reports,
    }


def format_sweep_markdown(sweep_payload: dict[str, Any]) -> str:
    """Format comprehensive Markdown summary for Phase 8.4 RRF experiments."""
    lines = [
        "# ResearchLens AI — Phase 8.4 Controlled Hybrid RRF Sweep",
        "",
        f"> **Research Caution:** {sweep_payload['research_caution']}",
        "",
        f"- **Benchmark SHA-256:** `{sweep_payload['benchmark_sha256']}`",
        f"- **Run Window (UTC):** `{sweep_payload['started_at_utc']}` -> `{sweep_payload['completed_at_utc']}`",
        "",
        "## 1. Aggregate Comparison Across Preserved Baselines & RRF Sweep",
        "",
        "| Config | w_dense | w_bm25 | cand_k | Ok / Fail | R@1 | R@3 | R@5 | R@10 | MRR@10 | nDCG@10 | HR@10 | DocR@10 |",
        "| --- | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in sweep_payload["comparison_rows"]:
        m = row["metrics"] or {}
        tag = f"`{row['config_id']}`" + (" *(ref)*" if row["is_preserved_reference"] else "")
        lines.append(
            f"| {tag} | {row['dense_weight']:.2f} | {row['bm25_weight']:.2f} | {row['candidate_k']} | "
            f"{row['succeeded']}/{row['failed']} | "
            f"{m.get('recall_at_1', 0.0):.4f} | {m.get('recall_at_3', 0.0):.4f} | "
            f"{m.get('recall_at_5', 0.0):.4f} | {m.get('recall_at_10', 0.0):.4f} | "
            f"{m.get('mrr_at_10', 0.0):.4f} | {m.get('ndcg_at_10', 0.0):.4f} | "
            f"{m.get('hit_rate_at_10', 0.0):.4f} | {m.get('doc_recall_at_10', 0.0):.4f} |"
        )

    lines.extend(
        [
            "",
            "## 2. Six Dense Zero-Hit Question Recovery (`R@10` / `MRR@10`)",
            "",
            "| Config | `rl-003` | `rl-010` | `rl-011` | `rl-013` | `rl-020` | `rl-031` |",
            "| --- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for row in sweep_payload["comparison_rows"]:
        cells = []
        for qid in DENSE_ZERO_HIT_IDS:
            z = row["zero_hit_questions"].get(qid, {})
            r10 = z.get("recall_at_10")
            mrr = z.get("mrr_at_10")
            cells.append(f"{r10:.3f}/{mrr:.3f}" if r10 is not None and mrr is not None else "-")
        lines.append(f"| `{row['config_id']}` | " + " | ".join(cells) + " |")

    lines.extend(
        [
            "",
            "## 3. Category Breakdown (`Recall@10` / `nDCG@10`)",
            "",
            "| Config | `factual` | `dataset_id` | `methodology` | `numerical` | `limitations` | `multi_hop` | `cross_paper` |",
            "| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    cats = [
        "factual",
        "dataset_identification",
        "methodology_identification",
        "numerical_result",
        "limitations",
        "multi_hop",
        "cross_paper_comparison",
    ]
    for row in sweep_payload["comparison_rows"]:
        by_cat = (row.get("breakdowns") or {}).get("by_category", {})
        c_cells = []
        for c in cats:
            cm = (by_cat.get(c, {}) or {}).get("metrics") or {}
            c_cells.append(
                f"{cm['recall_at_10']:.3f}/{cm['ndcg_at_10']:.3f}" if cm else "-"
            )
        lines.append(f"| `{row['config_id']}` | " + " | ".join(c_cells) + " |")

    lines.extend(
        [
            "",
            "## 4. Difficulty & Scope Breakdown (`Recall@10` / `MRR@10` / `nDCG@10`)",
            "",
            "| Config | `easy` | `medium` | `hard` | `single_doc` | `multi_doc` |",
            "| --- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for row in sweep_payload["comparison_rows"]:
        b = row.get("breakdowns") or {}
        d_cells = []
        for grp, key in [
            ("by_difficulty", "easy"),
            ("by_difficulty", "medium"),
            ("by_difficulty", "hard"),
            ("by_scope", "single_document"),
            ("by_scope", "multi_document"),
        ]:
            gm = ((b.get(grp, {}) or {}).get(key, {}) or {}).get("metrics") or {}
            d_cells.append(
                f"{gm['recall_at_10']:.3f}/{gm['mrr_at_10']:.3f}/{gm['ndcg_at_10']:.3f}" if gm else "-"
            )
        lines.append(f"| `{row['config_id']}` | " + " | ".join(d_cells) + " |")

    lines.extend(
        [
            "",
            "## 5. Stage Latency (Mean / P95 ms)",
            "",
            "| Config | `embed_query` | `dense_search` | `bm25_search` | `fusion` | Total |",
            "| --- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for row in sweep_payload["comparison_rows"]:
        lat = row.get("latency_ms") or {}
        if row["config_id"] == "dense_baseline":
            emb = lat.get("embed_query", {})
            dns = lat.get("qdrant_search", {})
            tot = lat.get("end_to_end_retrieval", {})
            bm = {}
            fus = {}
        else:
            emb = lat.get("embed_query_ms", {})
            dns = lat.get("dense_search_ms", {})
            bm = lat.get("bm25_search_ms", {})
            fus = lat.get("fusion_ms", {})
            tot = lat.get("total_ms", {}) if row["config_id"] != "bm25_only" else lat.get("total_ms", {})

        def _fmt(d: dict[str, Any]) -> str:
            return f"{d['mean_ms']:.1f}/{d['p95_ms']:.1f}" if d else "-"

        lines.append(
            f"| `{row['config_id']}` | {_fmt(emb)} | {_fmt(dns)} | {_fmt(bm)} | {_fmt(fus)} | {_fmt(tot)} |"
        )

    return "\n".join(lines) + "\n"


def write_phase84_reports(
    sweep_payload: dict[str, Any],
    *,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    timestamp_slug: str | None = None,
) -> dict[str, Path]:
    """Save timestamped JSON and Markdown reports for the Phase 8.4 sweep."""
    results_dir.mkdir(parents=True, exist_ok=True)
    slug = timestamp_slug or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    json_path = results_dir / f"phase8_4_rrf_sweep_v1_{slug}.json"
    md_path = results_dir / f"phase8_4_rrf_sweep_v1_{slug}.md"

    json_path.write_text(json.dumps(sweep_payload, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(format_sweep_markdown(sweep_payload), encoding="utf-8")
    return {"sweep_json": json_path, "sweep_md": md_path}


def main() -> int:
    """CLI entrypoint to run the controlled Phase 8.4 RRF optimization sweep."""
    parser = argparse.ArgumentParser(
        description="Run ResearchLens AI Phase 8.4 controlled RRF sweep."
    )
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCHMARK_PATH)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--expected-sha256", type=str, default=FROZEN_BENCHMARK_SHA256)
    args = parser.parse_args()

    get_engine()
    with SessionLocal() as db:
        payload = run_controlled_rrf_sweep(
            db=db,
            benchmark_path=args.benchmark,
            expected_sha256=args.expected_sha256,
        )
    paths = write_phase84_reports(payload, results_dir=args.results_dir)
    for k, p in paths.items():
        print(f"{k}: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
