"""Phase 10.1 reproducible end-to-end RAG evaluation runner and human-review generator."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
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
from app.core.exceptions import AppError
from app.database.session import SessionLocal, get_engine
from app.schemas.chat import GroundedAnswerResponse, RagMetadataSummary, RetrievalStrategy
from app.services.chunk_hydration import HydratedChunk
from app.services.rag_service import RagService
from evaluation.datasets.manager import BenchmarkDatasetManager
from evaluation.datasets.schema import BenchmarkDataset, BenchmarkQuestion, QuestionCategory, ReviewStatus
from evaluation.experiments.baseline_dense_eval import (
    DEFAULT_BENCHMARK_PATH,
    FROZEN_BENCHMARK_SHA256,
    compute_sha256_upper,
)
from evaluation.metrics.rag_eval_metrics import (
    JudgeAssessment,
    ModelTokenPricing,
    aggregate_phase10_results,
    evaluate_answer_correctness,
    evaluate_citation_quality,
    evaluate_faithfulness,
    evaluate_question_abstention,
    serialize_dataclass,
)
from evaluation.metrics.retrieval_metrics import (
    DEFAULT_BINARY_RELEVANCE_THRESHOLD,
    evaluate_question_ranking,
)

DEFAULT_PHASE10_RESULTS_DIR = Path("evaluation/results/phase10")


@dataclass(frozen=True)
class Phase10EvalConfig:
    """Immutable configuration governing a Phase 10 end-to-end RAG evaluation run."""

    benchmark_path: Path = DEFAULT_BENCHMARK_PATH
    expected_sha256: str = FROZEN_BENCHMARK_SHA256
    results_dir: Path = DEFAULT_PHASE10_RESULTS_DIR
    retrieval_strategy: RetrievalStrategy = RetrievalStrategy.HYBRID
    top_k: int = 10
    require_frozen_v1_counts: bool = True
    question_ids: tuple[str, ...] | None = None
    max_questions: int | None = None
    retry_failed_from: Path | None = None
    inter_question_delay_seconds: float = 0.5
    max_total_tokens_budget: int | None = None
    pricing: ModelTokenPricing | None = None
    run_label: str = "e2e_rag_v1"


def load_and_verify_full_benchmark(
    benchmark_path: Path,
    *,
    expected_sha256: str = FROZEN_BENCHMARK_SHA256,
    require_frozen_v1_counts: bool = True,
) -> tuple[BenchmarkDataset, str]:
    """Load benchmark_v1.json read-only, verify its SHA-256, and check all 40 questions."""
    if not benchmark_path.exists():
        raise FileNotFoundError(f"Benchmark file not found: {benchmark_path}")

    actual_sha256 = compute_sha256_upper(benchmark_path)
    expected_norm = expected_sha256.strip().upper()
    if actual_sha256 != expected_norm:
        raise ValueError(
            f"Benchmark SHA-256 mismatch for '{benchmark_path}': "
            f"expected {expected_norm}, got {actual_sha256}."
        )

    dataset = BenchmarkDatasetManager().load(benchmark_path)
    unapproved = [
        q.question_id for q in dataset.questions if q.review_status != ReviewStatus.APPROVED
    ]
    if unapproved:
        raise ValueError(f"Benchmark contains non-APPROVED questions: {unapproved}")

    if require_frozen_v1_counts:
        answerable = [q for q in dataset.questions if q.question_category != QuestionCategory.UNANSWERABLE]
        unanswerable = [q for q in dataset.questions if q.question_category == QuestionCategory.UNANSWERABLE]
        if len(dataset.questions) != 40 or len(answerable) != 35 or len(unanswerable) != 5:
            raise ValueError(
                "Frozen Benchmark v1 must contain 40 questions (35 answerable, 5 unanswerable); "
                f"got total={len(dataset.questions)}, answerable={len(answerable)}, "
                f"unanswerable={len(unanswerable)}."
            )

    return dataset, actual_sha256


def _select_questions(
    all_questions: list[BenchmarkQuestion],
    config: Phase10EvalConfig,
) -> list[BenchmarkQuestion]:
    selected = list(all_questions)
    if config.question_ids:
        wanted = set(config.question_ids)
        by_id = {q.question_id: q for q in selected}
        missing = [qid for qid in config.question_ids if qid not in by_id]
        if missing:
            raise ValueError(f"Unknown question_ids requested: {missing}")
        selected = [by_id[qid] for qid in config.question_ids if qid in wanted]
    if config.max_questions is not None:
        if config.max_questions < 1:
            raise ValueError("max_questions must be >= 1.")
        selected = selected[: config.max_questions]
    return selected


def _format_generated_answer_text(answer: GroundedAnswerResponse) -> str:
    if answer.abstained:
        reason = answer.abstention_reason or "Abstained due to insufficient evidence."
        return f"[ABSTAINED] {reason}"
    parts: list[str] = []
    if answer.answer_sections.direct_evidence:
        ev_lines = [
            f"- {item.statement} [{', '.join(item.citation_ids)}]"
            for item in answer.answer_sections.direct_evidence
        ]
        parts.append("Direct Evidence:\n" + "\n".join(ev_lines))
    if answer.answer_sections.explanation:
        parts.append("Explanation:\n" + answer.answer_sections.explanation)
    if answer.answer_sections.conflicts_or_gaps:
        parts.append("Conflicts/Gaps:\n" + answer.answer_sections.conflicts_or_gaps)
    return "\n\n".join(parts)


def evaluate_single_question(
    *,
    db: Session,
    rag_service: RagService,
    question: BenchmarkQuestion,
    strategy: RetrievalStrategy,
    top_k: int,
) -> dict[str, Any]:
    """Execute stateless production RAG on one benchmark question and score outputs."""
    is_unanswerable = question.question_category == QuestionCategory.UNANSWERABLE
    t0 = time.perf_counter()

    base_record: dict[str, Any] = {
        "question_id": question.question_id,
        "question": question.question,
        "question_category": question.question_category.value,
        "difficulty": question.difficulty.value,
        "is_unanswerable": is_unanswerable,
        "expected_answer": question.expected_answer,
        "relevant_document_ids": [str(d) for d in question.relevant_document_ids],
        "relevant_chunk_ids": [str(c) for c in question.relevant_chunk_ids],
        "relevant_page_numbers": list(question.relevant_page_numbers),
        "document_scope_mode": "corpus_all_eligible_documents",
        "judge_assessment": None,
    }

    try:
        answer, telemetry, hydrated_chunks = rag_service.evaluate_query_stateless(
            db=db,
            question=question.question,
            document_ids=None,
            retrieval_strategy=strategy,
            top_k=top_k,
        )
    except AppError as exc:
        total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            **base_record,
            "status": "FAILED",
            "abstained": None,
            "grounded": None,
            "generated_answer": None,
            "generated_answer_text": "",
            "retrieved_chunks": [],
            "citations": [],
            "retrieval_metrics": None,
            "answer_correctness": None,
            "faithfulness": None,
            "citation_quality": None,
            "abstention_quality": None,
            "latency_ms": {
                "embed_ms": None,
                "retrieval_ms": None,
                "generation_ms": None,
                "total_end_to_end_ms": total_ms,
            },
            "tokens": {"prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0},
            "model_info": {},
            "error_code": exc.code,
            "error_message": str(exc),
        }
    except Exception as exc:
        total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            **base_record,
            "status": "FAILED",
            "abstained": None,
            "grounded": None,
            "generated_answer": None,
            "generated_answer_text": "",
            "retrieved_chunks": [],
            "citations": [],
            "retrieval_metrics": None,
            "answer_correctness": None,
            "faithfulness": None,
            "citation_quality": None,
            "abstention_quality": None,
            "latency_ms": {
                "embed_ms": None,
                "retrieval_ms": None,
                "generation_ms": None,
                "total_end_to_end_ms": total_ms,
            },
            "tokens": {"prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0},
            "model_info": {},
            "error_code": type(exc).__name__,
            "error_message": str(exc),
        }

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    # Strictly separate Phase 8 retrieval evaluation over retrieved chunks (answerable only).
    retrieval_metrics_dict: dict[str, float] | None = None
    if not is_unanswerable:
        ranking = evaluate_question_ranking(
            retrieved_chunk_ids=[str(ch.chunk_id) for ch in hydrated_chunks],
            retrieved_document_ids=[str(ch.document_id) for ch in hydrated_chunks],
            relevant_chunk_ids=[str(c) for c in question.relevant_chunk_ids],
            relevant_document_ids=[str(d) for d in question.relevant_document_ids],
            question_relevance_grade=int(question.relevance_grade),
            binary_threshold=DEFAULT_BINARY_RELEVANCE_THRESHOLD,
        )
        retrieval_metrics_dict = ranking.to_dict()

    hydrated_by_chunk_id: dict[str, HydratedChunk] = {
        str(ch.chunk_id): ch for ch in hydrated_chunks
    }
    cited_chunk_texts_by_id: dict[str, str] = {}
    for cit in answer.citations:
        chunk_key = str(cit.chunk_id)
        if chunk_key in hydrated_by_chunk_id:
            cited_chunk_texts_by_id[str(cit.citation_id).strip()] = hydrated_by_chunk_id[chunk_key].content

    faithfulness = evaluate_faithfulness(
        answer=answer,
        retrieved_chunk_texts=[ch.content for ch in hydrated_chunks],
        cited_chunk_texts_by_id=cited_chunk_texts_by_id,
    )
    citation_quality = evaluate_citation_quality(
        question=question,
        answer=answer,
        hydrated_chunk_ids=set(hydrated_by_chunk_id.keys()),
        cited_chunk_texts_by_id=cited_chunk_texts_by_id,
        faithfulness=faithfulness,
    )
    answer_correctness = evaluate_answer_correctness(
        question=question,
        answer=answer,
    )
    abstention_quality = evaluate_question_abstention(
        question=question,
        answer=answer,
    )

    return {
        **base_record,
        "status": "SUCCEEDED",
        "abstained": answer.abstained,
        "grounded": answer.grounded,
        "generated_answer": answer.model_dump(mode="json"),
        "generated_answer_text": _format_generated_answer_text(answer),
        "retrieved_chunks": [
            {
                "chunk_id": str(ch.chunk_id),
                "document_id": str(ch.document_id),
                "document_title": ch.document_title or ch.original_filename,
                "page_number": ch.page_number,
                "chunk_index": ch.chunk_index,
                "section_name": ch.section_name,
                "retrieval_sources": list(ch.retrieval_sources),
            }
            for ch in hydrated_chunks
        ],
        "citations": [c.model_dump(mode="json") for c in answer.citations],
        "retrieval_metrics": retrieval_metrics_dict,
        "answer_correctness": serialize_dataclass(answer_correctness),
        "faithfulness": serialize_dataclass(faithfulness),
        "citation_quality": serialize_dataclass(citation_quality),
        "abstention_quality": serialize_dataclass(abstention_quality),
        "latency_ms": {
            "embed_ms": telemetry.embed_latency_ms,
            "retrieval_ms": telemetry.retrieval_latency_ms,
            "generation_ms": telemetry.generation_latency_ms,
            "total_end_to_end_ms": total_ms,
        },
        "tokens": {
            "prompt_tokens": telemetry.prompt_tokens,
            "output_tokens": telemetry.output_tokens,
            "total_tokens": telemetry.total_tokens,
        },
        "model_info": {
            "retrieval_strategy": telemetry.retrieval_strategy.value,
            "embedding_model": telemetry.embedding_model,
            "generation_model": telemetry.generation_model,
            "qa_prompt_version": telemetry.qa_prompt_version,
        },
        "error_code": None,
        "error_message": None,
    }


def _build_human_review_items(
    per_question_records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Produce human-reviewable records separating automated proxies from human decisions."""
    items: list[dict[str, Any]] = []
    for rec in per_question_records:
        retrieved = rec.get("retrieved_chunks") or []
        citations = rec.get("citations") or []
        doc_titles: list[str] = []
        seen_titles: set[str] = set()
        for entry in [*retrieved, *citations]:
            title = entry.get("document_title") or entry.get("original_filename")
            if isinstance(title, str) and title and title not in seen_titles:
                seen_titles.add(title)
                doc_titles.append(title)

        proposed_scores = {
            "is_human_verified": False,
            "answer_correctness_proxy": rec.get("answer_correctness"),
            "faithfulness": {
                k: v
                for k, v in (rec.get("faithfulness") or {}).items()
                if k != "claim_details"
            }
            if rec.get("faithfulness")
            else None,
            "citation_quality": rec.get("citation_quality"),
            "abstention_quality": rec.get("abstention_quality"),
            "judge_assessment": rec.get("judge_assessment"),
        }

        items.append(
            {
                "question_id": rec["question_id"],
                "question": rec["question"],
                "question_category": rec["question_category"],
                "difficulty": rec["difficulty"],
                "answerability": "unanswerable" if rec["is_unanswerable"] else "answerable",
                "status": rec["status"],
                "expected_answer": rec["expected_answer"],
                "generated_answer": rec.get("generated_answer_text") or "",
                "abstained": rec.get("abstained"),
                "retrieved_chunk_ids": [ch.get("chunk_id") for ch in retrieved],
                "source_document_titles": doc_titles,
                "citation_ids": [c.get("citation_id") for c in citations],
                "citation_excerpts": [
                    {
                        "citation_id": c.get("citation_id"),
                        "document_title": c.get("document_title") or c.get("original_filename"),
                        "page_number": c.get("page_number"),
                        "verified": c.get("verified"),
                        "excerpt": c.get("excerpt"),
                    }
                    for c in citations
                ],
                "proposed_evaluation_scores": proposed_scores,
                "reviewer_decision": "PENDING_REVIEW",
                "reviewer_notes": "",
            }
        )
    return items


def _build_group_breakdowns(
    per_question_records: list[dict[str, Any]],
    *,
    field: str,
    pricing: ModelTokenPricing | None,
) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for rec in per_question_records:
        key = str(rec.get(field) or "unknown")
        groups.setdefault(key, []).append(rec)
    return {
        key: aggregate_phase10_results(rows, pricing=pricing)
        for key, rows in sorted(groups.items())
    }


def _render_markdown_report(aggregate: dict[str, Any], per_question: list[dict[str, Any]]) -> str:
    exec_sum = aggregate["aggregated"]["execution_summary"]
    ret = aggregate["aggregated"]["retrieval_metrics"]
    corr = aggregate["aggregated"]["answer_correctness"]
    faith = aggregate["aggregated"]["faithfulness"]
    cit = aggregate["aggregated"]["citation_quality"]
    abs_q = aggregate["aggregated"]["abstention_quality"]
    lat = aggregate["aggregated"]["latency_ms"]
    tok = aggregate["aggregated"]["token_and_cost"]

    lines = [
        "# ResearchLens AI — Phase 10 End-to-End RAG Evaluation Report",
        "",
        "> [!NOTE]",
        "> Automated answer-correctness and faithfulness metrics are deterministic machine proxies (`is_human_verified: false`). Review the accompanying `*_human_review.md` file before recording human-confirmed scores.",
        "",
        "## 1. Benchmark Integrity & Run Configuration",
        "",
        f"- **Dataset:** `{aggregate['dataset_name']}` v`{aggregate['dataset_version']}` (`{aggregate['benchmark_path']}`)",
        f"- **SHA-256 Verified (Before):** `{aggregate['benchmark_sha256_before']}`",
        f"- **SHA-256 Verified (After):** `{aggregate['benchmark_sha256_after']}`",
        f"- **Retrieval Strategy:** `{aggregate['run_config']['retrieval_strategy']}` (top_k={aggregate['run_config']['top_k']}, corpus_all_eligible_documents)",
        f"- **Started (UTC):** `{aggregate['started_at_utc']}`",
        f"- **Completed (UTC):** `{aggregate['completed_at_utc']}`",
        "",
        "## 2. Execution Coverage",
        "",
        f"- Total Questions Targeted: **{exec_sum['total_questions']}**",
        f"- Succeeded: **{exec_sum['succeeded']}** (Answerable: {exec_sum['answerable_succeeded']}, Unanswerable: {exec_sum['unanswerable_succeeded']})",
        f"- Failed: **{exec_sum['failed']}**",
        f"- Not Executed (Budget Cap): **{exec_sum['not_executed']}**",
        "",
        "## 3. Retrieval Quality (Separate from Generation Quality)",
        "",
    ]
    if ret:
        lines.extend(
            [
                "| Metric | Score |",
                "| --- | ---: |",
                f"| Recall@1 | {ret.get('recall_at_1', 0.0):.4f} |",
                f"| Recall@3 | {ret.get('recall_at_3', 0.0):.4f} |",
                f"| Recall@5 | {ret.get('recall_at_5', 0.0):.4f} |",
                f"| Recall@10 | {ret.get('recall_at_10', 0.0):.4f} |",
                f"| MRR@10 | {ret.get('mrr_at_10', 0.0):.4f} |",
                f"| nDCG@10 | {ret.get('ndcg_at_10', 0.0):.4f} |",
                f"| HitRate@10 | {ret.get('hit_rate_at_10', 0.0):.4f} |",
                f"| DocRecall@10 | {ret.get('doc_recall_at_10', 0.0):.4f} |",
            ]
        )
    else:
        lines.append("_No answerable retrieval metrics recorded._")

    lines.extend(
        [
            "",
            "## 4. Answer Quality, Faithfulness, Citations & Abstention",
            "",
            f"- **Answer Correctness Proxy (`n={corr.get('sample_size', 0)}`, `is_human_verified={corr.get('is_human_verified')}`):** "
            + (
                f"Key-Term Recall={corr['mean_factual_key_term_recall']:.4f}, "
                f"Completeness={corr['mean_completeness']:.4f}, "
                f"Question Relevance={corr['mean_question_relevance']:.4f}, "
                f"Token F1={corr['mean_expected_token_f1']:.4f}"
                if corr.get("sample_size", 0) > 0
                else "No answerable samples evaluated."
            ),
            f"- **Faithfulness (`n={faith.get('sample_size', 0)}`):** "
            + (
                f"Supported Claims={faith['supported_claims']}/{faith['total_claims']} "
                f"(micro={faith['micro_faithfulness_ratio']:.4f}, macro={faith['macro_faithfulness_ratio']:.4f}, "
                f"unsupported={faith['unsupported_claims']})"
                if faith.get("sample_size", 0) > 0
                else "No non-abstained answerable claims."
            ),
            f"- **Citation Quality (`n={cit.get('sample_size', 0)}`):** "
            + (
                f"Valid={cit['total_valid_citations']}/{cit['total_emitted_citations']}, "
                f"Invalid={cit['total_invalid_citations']}, "
                f"Missing-Citation Claims={cit['total_missing_citation_claims']}, "
                f"Doc Precision={cit['mean_citation_doc_precision']:.4f}, "
                f"Chunk Coverage={cit['mean_citation_chunk_coverage']:.4f}, "
                f"Citation-to-Claim Support={cit['mean_citation_claim_support_rate']:.4f}"
                if cit.get("sample_size", 0) > 0
                else "No non-abstained cited answers."
            ),
            f"- **Abstention Quality:** "
            f"Unanswerable (`n={abs_q['unanswerable_sample_size']}`): "
            f"Correct Abstention Rate={abs_q['correct_abstention_rate']}, "
            f"False Answer Rate={abs_q['false_answer_rate']}, "
            f"Unsupported Answer Rate={abs_q['unsupported_answer_rate']} | "
            f"Answerable (`n={abs_q['answerable_sample_size']}`): "
            f"Incorrect Abstention Rate={abs_q['incorrect_abstention_rate']}",
            "",
            "## 5. Latency, Tokens & Cost",
            "",
            "| Stage | Count | Median (ms) | P95 (ms) | Mean (ms) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for key, label in [
        ("embed_query_ms", "Query Embedding"),
        ("retrieval_ms", "Retrieval"),
        ("generation_ms", "Gemini Generation"),
        ("total_end_to_end_ms", "Total End-to-End"),
    ]:
        bucket = lat[key]
        lines.append(
            f"| {label} | {int(bucket['count'])} | {bucket['p50_ms']:.1f} | {bucket['p95_ms']:.1f} | {bucket['mean_ms']:.1f} |"
        )
    if lat.get("small_sample_note"):
        lines.extend(["", f"_{lat['small_sample_note']}_"])
    lines.extend(
        [
            "",
            f"- **Tokens:** Prompt={tok['prompt_tokens']}, Output={tok['output_tokens']}, Total={tok['total_tokens']}",
            f"- **API Cost:** {tok['estimated_cost_usd']} ({tok['cost_note']})",
            "",
            "## 6. Errors & Failures",
            "",
        ]
    )
    errors = aggregate["aggregated"]["errors"]
    if errors:
        for err in errors:
            lines.append(f"- `{err['question_id']}` (`{err['error_code']}`): {err['error_message']}")
    else:
        lines.append("_No failed questions recorded in this run._")

    lines.extend(["", "## 7. Per-Question Summary", ""])
    lines.append("| ID | Category | Status | Abstained | Faithfulness | Cit-Claim Support | End-to-End (ms) |")
    lines.append("| --- | --- | --- | --- | ---: | ---: | ---: |")
    for rec in per_question:
        f_ratio = (rec.get("faithfulness") or {}).get("faithfulness_ratio")
        c_sup = (rec.get("citation_quality") or {}).get("citation_claim_support_rate")
        e2e = (rec.get("latency_ms") or {}).get("total_end_to_end_ms")
        lines.append(
            f"| {rec['question_id']} | {rec['question_category']} | {rec['status']} | "
            f"{rec.get('abstained')} | "
            f"{f'{f_ratio:.3f}' if isinstance(f_ratio, (int, float)) else '—'} | "
            f"{f'{c_sup:.3f}' if isinstance(c_sup, (int, float)) else '—'} | "
            f"{f'{e2e:.1f}' if isinstance(e2e, (int, float)) else '—'} |"
        )
    return "\n".join(lines) + "\n"


def _render_human_review_markdown(review_items: list[dict[str, Any]], benchmark_sha: str) -> str:
    lines = [
        "# Phase 10 Human Review Sheet",
        "",
        f"- **Benchmark SHA-256:** `{benchmark_sha}`",
        "- **Verification Rule:** Machine scores below (`proposed_evaluation_scores`) are unconfirmed automated proxies (`is_human_verified: false`). Set `reviewer_decision` (`APPROVE`, `REVISE`, `FAIL_HALLUCINATION`, `FAIL_ABSTENTION`, etc.) after manual inspection.",
        "",
    ]
    for item in review_items:
        lines.extend(
            [
                f"## {item['question_id']} ({item['question_category']} • {item['difficulty']} • {item['answerability']})",
                "",
                f"**Question:** {item['question']}",
                "",
                f"**Expected Answer:** {item['expected_answer']}",
                "",
                f"**Generated Answer (abstained={item['abstained']}):**",
                "",
                item["generated_answer"] or "_No answer generated (see error status)._",
                "",
                f"**Source Document Titles:** {', '.join(item['source_document_titles']) or 'None'}",
                f"**Retrieved Chunk IDs:** `{', '.join(item['retrieved_chunk_ids']) or 'None'}`",
                f"**Citation IDs:** `{', '.join(item['citation_ids']) or 'None'}`",
                "",
                "**Citation Excerpts:**",
            ]
        )
        if item["citation_excerpts"]:
            for ex in item["citation_excerpts"]:
                lines.append(
                    f"- `[{ex['citation_id']}]` ({ex['document_title']}, p.{ex['page_number']}, verified={ex['verified']}): \"{ex['excerpt']}\""
                )
        else:
            lines.append("- None")
        lines.extend(
            [
                "",
                f"**Proposed Automated Scores (`is_human_verified=false`):** `{json.dumps(item['proposed_evaluation_scores'], ensure_ascii=False)}`",
                f"**Reviewer Decision:** `{item['reviewer_decision']}`",
                "**Reviewer Notes:** ",
                "",
                "---",
                "",
            ]
        )
    return "\n".join(lines)


def run_phase10_evaluation(
    *,
    db: Session,
    rag_service: RagService,
    config: Phase10EvalConfig,
) -> dict[str, Any]:
    """Execute controlled Phase 10 RAG evaluation and write versioned outputs to disk."""
    started_at = datetime.now(timezone.utc)
    dataset, sha_before = load_and_verify_full_benchmark(
        config.benchmark_path,
        expected_sha256=config.expected_sha256,
        require_frozen_v1_counts=config.require_frozen_v1_counts,
    )
    selected_questions = _select_questions(dataset.questions, config)

    prior_by_id: dict[str, dict[str, Any]] = {}
    if config.retry_failed_from is not None:
        prior_payload = json.loads(config.retry_failed_from.read_text(encoding="utf-8"))
        prior_sha = prior_payload.get("benchmark_sha256_before")
        if prior_sha and prior_sha != sha_before:
            raise ValueError(
                f"Prior run '{config.retry_failed_from}' benchmark SHA-256 '{prior_sha}' "
                f"does not match '{sha_before}'."
            )
        for rec in prior_payload.get("per_question_results", []):
            if isinstance(rec, dict) and isinstance(rec.get("question_id"), str):
                prior_by_id[rec["question_id"]] = rec

    per_question_records: list[dict[str, Any]] = []
    cumulative_tokens = 0
    budget_exceeded = False

    for idx, question in enumerate(selected_questions):
        existing = prior_by_id.get(question.question_id)
        if existing and existing.get("status") == "SUCCEEDED":
            per_question_records.append(existing)
            cumulative_tokens += int((existing.get("tokens") or {}).get("total_tokens") or 0)
            continue

        if (
            config.max_total_tokens_budget is not None
            and cumulative_tokens >= config.max_total_tokens_budget
        ):
            budget_exceeded = True

        if budget_exceeded:
            per_question_records.append(
                {
                    "question_id": question.question_id,
                    "question": question.question,
                    "question_category": question.question_category.value,
                    "difficulty": question.difficulty.value,
                    "is_unanswerable": question.question_category == QuestionCategory.UNANSWERABLE,
                    "expected_answer": question.expected_answer,
                    "relevant_document_ids": [str(d) for d in question.relevant_document_ids],
                    "relevant_chunk_ids": [str(c) for c in question.relevant_chunk_ids],
                    "relevant_page_numbers": list(question.relevant_page_numbers),
                    "document_scope_mode": "corpus_all_eligible_documents",
                    "judge_assessment": None,
                    "status": "NOT_EXECUTED_BUDGET",
                    "abstained": None,
                    "grounded": None,
                    "generated_answer": None,
                    "generated_answer_text": "",
                    "retrieved_chunks": [],
                    "citations": [],
                    "retrieval_metrics": None,
                    "answer_correctness": None,
                    "faithfulness": None,
                    "citation_quality": None,
                    "abstention_quality": None,
                    "latency_ms": None,
                    "tokens": {"prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0},
                    "model_info": {},
                    "error_code": "TOKEN_BUDGET_REACHED",
                    "error_message": f"Stopped before execution because cumulative tokens ({cumulative_tokens}) reached budget ({config.max_total_tokens_budget}).",
                }
            )
            continue

        record = evaluate_single_question(
            db=db,
            rag_service=rag_service,
            question=question,
            strategy=config.retrieval_strategy,
            top_k=config.top_k,
        )
        per_question_records.append(record)
        cumulative_tokens += int((record.get("tokens") or {}).get("total_tokens") or 0)

        if config.inter_question_delay_seconds > 0 and idx < len(selected_questions) - 1:
            time.sleep(config.inter_question_delay_seconds)

    completed_at = datetime.now(timezone.utc)
    sha_after = compute_sha256_upper(config.benchmark_path)
    if sha_after != sha_before:
        raise RuntimeError(
            f"Frozen benchmark modified during evaluation! before={sha_before}, after={sha_after}"
        )

    aggregated = aggregate_phase10_results(per_question_records, pricing=config.pricing)
    category_breakdown = _build_group_breakdowns(
        per_question_records,
        field="question_category",
        pricing=config.pricing,
    )
    difficulty_breakdown = _build_group_breakdowns(
        per_question_records,
        field="difficulty",
        pricing=config.pricing,
    )
    human_review_items = _build_human_review_items(per_question_records)

    ts = completed_at.strftime("%Y%m%dT%H%M%SZ")
    config.results_dir.mkdir(parents=True, exist_ok=True)

    per_question_path = config.results_dir / f"{config.run_label}_{ts}_per_question.json"
    aggregate_path = config.results_dir / f"{config.run_label}_{ts}_aggregate.json"
    report_md_path = config.results_dir / f"{config.run_label}_{ts}_report.md"
    review_json_path = config.results_dir / f"{config.run_label}_{ts}_human_review.json"
    review_md_path = config.results_dir / f"{config.run_label}_{ts}_human_review.md"

    per_question_payload = {
        "experiment_name": "phase10_e2e_rag_evaluation",
        "dataset_name": dataset.dataset_name,
        "dataset_version": dataset.dataset_version,
        "benchmark_path": config.benchmark_path.as_posix(),
        "benchmark_sha256_before": sha_before,
        "benchmark_sha256_after": sha_after,
        "started_at_utc": started_at.isoformat(),
        "completed_at_utc": completed_at.isoformat(),
        "run_config": {
            "retrieval_strategy": config.retrieval_strategy.value,
            "top_k": config.top_k,
            "scope_mode": "corpus_all_eligible_documents",
            "question_count_requested": len(selected_questions),
            "question_ids_filter": list(config.question_ids) if config.question_ids else None,
            "max_questions": config.max_questions,
            "max_total_tokens_budget": config.max_total_tokens_budget,
            "retry_failed_from": config.retry_failed_from.as_posix() if config.retry_failed_from else None,
        },
        "per_question_results": per_question_records,
    }

    aggregate_payload = {
        "experiment_name": "phase10_e2e_rag_evaluation",
        "dataset_name": dataset.dataset_name,
        "dataset_version": dataset.dataset_version,
        "benchmark_path": config.benchmark_path.as_posix(),
        "benchmark_sha256_before": sha_before,
        "benchmark_sha256_after": sha_after,
        "benchmark_integrity_verified": sha_before == sha_after == config.expected_sha256.strip().upper(),
        "started_at_utc": started_at.isoformat(),
        "completed_at_utc": completed_at.isoformat(),
        "run_config": per_question_payload["run_config"],
        "aggregated": aggregated,
        "breakdowns": {
            "by_category": category_breakdown,
            "by_difficulty": difficulty_breakdown,
        },
        "artifacts": {
            "per_question_json": per_question_path.as_posix(),
            "aggregate_json": aggregate_path.as_posix(),
            "markdown_report": report_md_path.as_posix(),
            "human_review_json": review_json_path.as_posix(),
            "human_review_markdown": review_md_path.as_posix(),
        },
    }

    review_payload = {
        "benchmark_sha256": sha_after,
        "generated_at_utc": completed_at.isoformat(),
        "human_verification_warning": "Machine scores are automated proxies (is_human_verified=false). Populate reviewer_decision and reviewer_notes manually.",
        "items": human_review_items,
    }

    per_question_path.write_text(
        json.dumps(per_question_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    aggregate_path.write_text(
        json.dumps(aggregate_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    report_md_path.write_text(
        _render_markdown_report(aggregate_payload, per_question_records),
        encoding="utf-8",
    )
    review_json_path.write_text(
        json.dumps(review_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    review_md_path.write_text(
        _render_human_review_markdown(human_review_items, sha_after),
        encoding="utf-8",
    )

    return aggregate_payload


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for Phase 10 end-to-end RAG benchmark execution."""
    parser = argparse.ArgumentParser(
        description="Run ResearchLens AI Phase 10 End-to-End RAG Evaluation."
    )
    parser.add_argument("--benchmark-path", type=Path, default=DEFAULT_BENCHMARK_PATH)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_PHASE10_RESULTS_DIR)
    parser.add_argument(
        "--strategy",
        choices=["hybrid", "bm25", "dense"],
        default="hybrid",
    )
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--question-ids", nargs="*", default=None)
    parser.add_argument("--max-questions", type=int, default=None)
    parser.add_argument("--retry-failed-from", type=Path, default=None)
    parser.add_argument("--delay-seconds", type=float, default=0.5)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--run-label", type=str, default="e2e_rag_v1")
    args = parser.parse_args(argv)

    settings = get_settings()
    config = Phase10EvalConfig(
        benchmark_path=args.benchmark_path,
        results_dir=args.results_dir,
        retrieval_strategy=RetrievalStrategy(args.strategy),
        top_k=args.top_k,
        question_ids=tuple(args.question_ids) if args.question_ids else None,
        max_questions=args.max_questions,
        retry_failed_from=args.retry_failed_from,
        inter_question_delay_seconds=args.delay_seconds,
        max_total_tokens_budget=args.max_tokens,
        run_label=args.run_label,
    )

    get_engine(settings)
    rag_service = RagService(settings=settings, allow_unscoped_workspace_search=True)
    with SessionLocal() as db:
        summary = run_phase10_evaluation(
            db=db,
            rag_service=rag_service,
            config=config,
        )
    print(json.dumps(summary["aggregated"]["execution_summary"], indent=2))
    print("Artifacts:", json.dumps(summary["artifacts"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
